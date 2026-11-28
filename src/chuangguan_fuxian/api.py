import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from chuangguan_fuxian.quiz import (
    InvalidQuizOutput,
    ModelProviderError,
    ModelProviderNotConfigured,
    ModelProviderTimeout,
    OpenAIQuizGenerator,
    QuizGenerator,
)
from chuangguan_fuxian.schemas import GenerateQuizRequest, QuizResponse
from chuangguan_fuxian.settings import get_settings

logger = logging.getLogger(__name__)


def create_app(generator: QuizGenerator | None = None) -> FastAPI:
    quiz_generator = generator or OpenAIQuizGenerator(get_settings())

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            await quiz_generator.aclose()

    app = FastAPI(title="闯关学习 API", version="1.0.0", lifespan=lifespan)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/quiz/generate", response_model=QuizResponse)
    async def generate_quiz(request: GenerateQuizRequest) -> QuizResponse:
        try:
            return await quiz_generator.generate(request.content)
        except ModelProviderNotConfigured as exc:
            logger.error("AI provider configuration is incomplete")
            raise HTTPException(
                status_code=503,
                detail="AI 服务尚未完成配置，请检查后端环境变量。",
            ) from exc
        except ModelProviderTimeout as exc:
            raise HTTPException(
                status_code=504,
                detail="生成题目超时，请检查网络后重试。",
            ) from exc
        except InvalidQuizOutput as exc:
            raise HTTPException(
                status_code=502,
                detail="生成结果未通过题目校验，请重试。",
            ) from exc
        except ModelProviderError as exc:
            raise HTTPException(
                status_code=502,
                detail="AI 服务暂时不可用，请稍后重试。",
            ) from exc

    return app


app = create_app()
