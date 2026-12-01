import base64
import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import AuthContext, _as_utc, _profile, api_error, get_auth_context, utcnow
from app.completion import (
    AnswerSubmissionError,
    CompletionTicketConfigurationError,
    CompletionTicketError,
    verify_answer_submissions,
    verify_completion_ticket,
)
from app.db import get_session
from app.db_models import QuizHistoryModel, UserModel
from app.models import (
    HistoryCompletionRequest,
    HistoryDetail,
    HistoryPage,
    HistorySummary,
)


router = APIRouter(prefix="/api/v1/users/me", tags=["users"])


def _summary(history: QuizHistoryModel) -> HistorySummary:
    return HistorySummary(
        id=history.id,
        quiz_id=history.quiz_id,
        title=history.title,
        completed_at=_as_utc(history.completed_at),
        question_count=history.question_count,
        correct_count=history.correct_count,
        accuracy=history.accuracy,
        xp_awarded=history.xp_awarded,
    )


def _encode_cursor(history: QuizHistoryModel) -> str:
    payload = json.dumps(
        {"completed_at": history.completed_at.isoformat(), "id": history.id},
        separators=(",", ":"),
    ).encode("utf-8")
    return base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=")


def _decode_cursor(cursor: str) -> tuple[datetime, str]:
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4))
        value = json.loads(raw.decode("utf-8"))
        completed_at = datetime.fromisoformat(value["completed_at"])
        if completed_at.tzinfo is not None:
            completed_at = completed_at.astimezone(timezone.utc).replace(tzinfo=None)
        history_id = str(uuid.UUID(value["id"]))
        return completed_at, history_id
    except (ValueError, KeyError, TypeError, UnicodeDecodeError) as exc:
        raise api_error(422, 4221, "历史记录游标无效") from exc


@router.get("")
async def get_my_profile(
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
):
    profile = await _profile(session, auth.user)
    return {"code": 0, "message": "ok", "data": profile}


@router.get("/history")
async def list_my_history(
    limit: int = Query(default=20, ge=1, le=50),
    cursor: str | None = None,
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
):
    query = select(QuizHistoryModel).where(QuizHistoryModel.user_id == auth.user.id)
    if cursor:
        completed_at, history_id = _decode_cursor(cursor)
        query = query.where(
            or_(
                QuizHistoryModel.completed_at < completed_at,
                and_(
                    QuizHistoryModel.completed_at == completed_at,
                    QuizHistoryModel.id < history_id,
                ),
            )
        )
    query = query.order_by(
        QuizHistoryModel.completed_at.desc(),
        QuizHistoryModel.id.desc(),
    ).limit(limit + 1)
    rows = list((await session.scalars(query)).all())
    has_more = len(rows) > limit
    items = rows[:limit]
    next_cursor = _encode_cursor(items[-1]) if has_more and items else None
    return {
        "code": 0,
        "message": "ok",
        "data": HistoryPage(
            items=[_summary(row) for row in items],
            next_cursor=next_cursor,
        ),
    }


@router.get("/history/{history_id}")
async def get_my_history_detail(
    history_id: str,
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
):
    history = await session.scalar(
        select(QuizHistoryModel).where(
            QuizHistoryModel.id == history_id,
            QuizHistoryModel.user_id == auth.user.id,
        )
    )
    if history is None:
        raise api_error(404, 4041, "历史记录不存在")
    detail = HistoryDetail(
        **_summary(history).model_dump(),
        questions=history.questions_json,
        answer_records=history.answers_json,
        report=history.report_json,
    )
    return {"code": 0, "message": "ok", "data": detail}


@router.post("/history", status_code=201)
async def save_completed_history(
    payload: HistoryCompletionRequest,
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
):
    try:
        verify_completion_ticket(payload.completion_ticket, payload.quiz)
        answer_records = verify_answer_submissions(
            payload.quiz,
            payload.answer_records,
        )
    except CompletionTicketError as exc:
        status_code = 422 if isinstance(exc, AnswerSubmissionError) else 400
        code = 4221 if status_code == 422 else 4002
        raise api_error(status_code, code, str(exc)) from exc
    except CompletionTicketConfigurationError as exc:
        raise api_error(503, 5033, "闯关保存服务尚未配置") from exc

    correct_count = sum(1 for answer in answer_records if answer["is_correct"])
    question_count = len(payload.quiz.questions)
    accuracy = round(correct_count * 100 / question_count)
    xp_awarded = 10 + correct_count * 2
    report_json = payload.report.model_dump(mode="json")
    report_json["accuracy"] = accuracy

    async def find_existing() -> QuizHistoryModel | None:
        return await session.scalar(
            select(QuizHistoryModel).where(
                QuizHistoryModel.quiz_id == payload.quiz.quiz_id
            )
        )

    existing = await find_existing()
    if existing is not None:
        if existing.user_id != auth.user.id:
            raise api_error(409, 4091, "该闯关已保存到其他账户")
        return JSONResponse(
            status_code=200,
            content={
                "code": 0,
                "message": "ok",
                "data": _summary(existing).model_dump(mode="json"),
            },
        )

    history = QuizHistoryModel(
        id=str(uuid.uuid4()),
        user_id=auth.user.id,
        quiz_id=payload.quiz.quiz_id,
        title=payload.quiz.title,
        completed_at=utcnow(),
        question_count=question_count,
        correct_count=correct_count,
        accuracy=accuracy,
        xp_awarded=xp_awarded,
        questions_json=[
            question.model_dump(mode="json") for question in payload.quiz.questions
        ],
        answers_json=answer_records,
        report_json=report_json,
    )
    session.add(history)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        existing = await find_existing()
        if existing is not None and existing.user_id == auth.user.id:
            return JSONResponse(
                status_code=200,
                content={
                    "code": 0,
                    "message": "ok",
                    "data": _summary(existing).model_dump(mode="json"),
                },
            )
        raise api_error(409, 4091, "该闯关已保存到其他账户")

    return {
        "code": 0,
        "message": "ok",
        "data": _summary(history),
    }


@router.delete("")
async def delete_my_account(
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
):
    user: UserModel = auth.user
    await session.delete(user)
    await session.commit()
    return {"code": 0, "message": "ok", "data": {"deleted": True}}
