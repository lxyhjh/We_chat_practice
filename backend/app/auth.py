import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import httpx
import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_session
from app.db_models import AuthSessionModel, UserModel
from app.models import RefreshTokenRequest, TokenData, UserProfile, WechatLoginRequest


router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthContext:
    user: UserModel
    auth_session: AuthSessionModel


class WechatLoginError(RuntimeError):
    pass


class WechatConfigurationError(RuntimeError):
    pass


def api_error(status_code: int, code: int, message: str) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail={"code": code, "message": message},
    )


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def _require_jwt_secret() -> str:
    secret = get_settings().jwt_secret
    if len(secret.encode("utf-8")) < 32:
        raise api_error(503, 5032, "用户登录服务尚未配置")
    return secret


def _refresh_hash(refresh_token: str) -> str:
    return hashlib.sha256(refresh_token.encode("utf-8")).hexdigest()


def _new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def _issue_access_token(user_id: str, session_id: str) -> str:
    settings = get_settings()
    now = utcnow()
    expires = now + timedelta(minutes=settings.access_token_minutes)
    claims = {
        "sub": user_id,
        "sid": session_id,
        "iat": now,
        "exp": expires,
        "iss": settings.jwt_issuer,
    }
    return jwt.encode(claims, _require_jwt_secret(), algorithm="HS256")


async def exchange_wechat_code(code: str) -> dict[str, str]:
    settings = get_settings()
    if not settings.wechat_app_id or not settings.wechat_app_secret:
        raise WechatConfigurationError("微信登录服务尚未配置")
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                "https://api.weixin.qq.com/sns/jscode2session",
                params={
                    "appid": settings.wechat_app_id,
                    "secret": settings.wechat_app_secret,
                    "js_code": code,
                    "grant_type": "authorization_code",
                },
            )
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise WechatLoginError("微信登录暂不可用") from exc

    if not isinstance(payload, dict) or payload.get("errcode") or not payload.get("openid"):
        raise WechatLoginError("微信登录凭证无效或已过期")
    return payload


async def _profile(session: AsyncSession, user: UserModel) -> UserProfile:
    from app.db_models import QuizHistoryModel
    from sqlalchemy import func

    total_xp, completed_count = (
        await session.execute(
            select(
                func.coalesce(func.sum(QuizHistoryModel.xp_awarded), 0),
                func.count(QuizHistoryModel.id),
            ).where(QuizHistoryModel.user_id == user.id)
        )
    ).one()
    return UserProfile(
        id=user.id,
        created_at=_as_utc(user.created_at),
        total_xp=total_xp,
        completed_quiz_count=completed_count,
    )


async def _token_data(
    session: AsyncSession,
    user: UserModel,
    auth_session: AuthSessionModel,
    refresh_token: str,
) -> TokenData:
    settings = get_settings()
    return TokenData(
        access_token=_issue_access_token(user.id, auth_session.id),
        refresh_token=refresh_token,
        expires_in=settings.access_token_minutes * 60,
        user=await _profile(session, user),
    )


async def _issue_login_session(
    session: AsyncSession,
    app_id: str,
    openid: str,
) -> TokenData:
    user = await session.scalar(
        select(UserModel).where(
            UserModel.app_id == app_id,
            UserModel.openid == openid,
        )
    )
    if user is None:
        user = UserModel(
            id=str(uuid.uuid4()),
            app_id=app_id,
            openid=openid,
        )
        session.add(user)
        try:
            await session.flush()
        except IntegrityError:
            await session.rollback()
            user = await session.scalar(
                select(UserModel).where(
                    UserModel.app_id == app_id,
                    UserModel.openid == openid,
                )
            )
            if user is None:
                raise

    refresh_token = _new_refresh_token()
    auth_session = AuthSessionModel(
        id=str(uuid.uuid4()),
        user_id=user.id,
        refresh_token_hash=_refresh_hash(refresh_token),
        expires_at=utcnow() + timedelta(days=get_settings().refresh_token_days),
    )
    session.add(auth_session)
    await session.commit()
    return await _token_data(session, user, auth_session, refresh_token)


@router.post("/wechat/login")
async def wechat_login(payload: WechatLoginRequest, session: AsyncSession = Depends(get_session)):
    try:
        identity = await exchange_wechat_code(payload.code)
        settings = get_settings()
        if not settings.wechat_app_id:
            raise WechatLoginError("微信登录服务尚未配置")
        data = await _issue_login_session(session, settings.wechat_app_id, identity["openid"])
        return {"code": 0, "message": "ok", "data": data}
    except WechatLoginError as exc:
        raise api_error(401, 4011, str(exc)) from exc
    except WechatConfigurationError as exc:
        raise api_error(503, 5032, str(exc)) from exc


@router.post("/test/login")
async def test_login(session: AsyncSession = Depends(get_session)):
    settings = get_settings()
    if not settings.test_login_enabled:
        raise api_error(403, 4013, "测试登录未开启")
    data = await _issue_login_session(
        session,
        settings.wechat_app_id or "test-login",
        "test-guest",
    )
    return {"code": 0, "message": "ok", "data": data}


async def get_auth_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    session: AsyncSession = Depends(get_session),
) -> AuthContext:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise api_error(401, 4010, "请先登录")
    try:
        claims = jwt.decode(
            credentials.credentials,
            _require_jwt_secret(),
            algorithms=["HS256"],
            issuer=get_settings().jwt_issuer,
            options={"require": ["sub", "sid", "iat", "exp", "iss"]},
        )
        user_id = str(claims["sub"])
        session_id = str(claims["sid"])
    except (InvalidTokenError, KeyError, TypeError) as exc:
        raise api_error(401, 4010, "登录凭证无效或已过期") from exc

    auth_session = await session.get(AuthSessionModel, session_id)
    if (
        auth_session is None
        or auth_session.user_id != user_id
        or auth_session.revoked_at is not None
        or _as_utc(auth_session.expires_at) <= utcnow()
    ):
        raise api_error(401, 4010, "登录凭证无效或已过期")
    user = await session.get(UserModel, user_id)
    if user is None:
        raise api_error(401, 4010, "登录凭证无效或已过期")
    return AuthContext(user=user, auth_session=auth_session)


@router.post("/refresh")
async def refresh_login(
    payload: RefreshTokenRequest,
    session: AsyncSession = Depends(get_session),
):
    auth_session = await session.scalar(
        select(AuthSessionModel)
        .where(
            AuthSessionModel.refresh_token_hash == _refresh_hash(payload.refresh_token),
        )
        .with_for_update()
    )
    if (
        auth_session is None
        or auth_session.revoked_at is not None
        or _as_utc(auth_session.expires_at) <= utcnow()
    ):
        raise api_error(401, 4010, "刷新凭证无效或已过期")

    user = await session.get(UserModel, auth_session.user_id)
    if user is None:
        raise api_error(401, 4010, "刷新凭证无效或已过期")

    refresh_token = _new_refresh_token()
    auth_session.refresh_token_hash = _refresh_hash(refresh_token)
    await session.commit()
    return {
        "code": 0,
        "message": "ok",
        "data": await _token_data(session, user, auth_session, refresh_token),
    }


@router.post("/logout")
async def logout(
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
):
    auth.auth_session.revoked_at = utcnow()
    await session.commit()
    return {"code": 0, "message": "ok", "data": {"logged_out": True}}
