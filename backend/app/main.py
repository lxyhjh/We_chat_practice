from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.models import (
    ApiResponse,
    QuizGenerateRequest,
    QuizGenerateResponse,
    ReportGenerateRequest,
)
from app.services import (
    generate_quiz_async,
    generate_quiz,
    generate_report,
    get_quiz_task_status,
)


app = FastAPI(title="鱼皮 AI 闯关学习", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(KeyError)
async def task_not_found(request: Request, exc: KeyError):
    return JSONResponse(
        status_code=404,
        content=ApiResponse(code=4040, message="任务不存在").model_dump(),
    )


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content=ApiResponse(code=5000, message="服务器内部错误，请稍后重试").model_dump(),
    )


@app.get("/api/v1/health")
async def health():
    return ApiResponse(code=0, message="ok", data={"status": "healthy"})


@app.post("/api/v1/quiz/generate")
async def quiz_generate(req: QuizGenerateRequest):
    try:
        result = await generate_quiz(req)
        return ApiResponse(code=0, message="ok", data=result.model_dump())
    except Exception as exc:
        return JSONResponse(
            status_code=500,
            content=ApiResponse(code=5001, message=f"题库生成失败：{exc}").model_dump(),
        )


@app.post("/api/v1/quiz/generate/async")
async def quiz_generate_async(req: QuizGenerateRequest):
    task_id = generate_quiz_async(req)
    return ApiResponse(code=0, message="ok", data={"task_id": task_id})


@app.get("/api/v1/quiz/task/{task_id}")
async def quiz_task_status(task_id: str):
    task = get_quiz_task_status(task_id)
    return ApiResponse(code=0, message="ok", data=task)


@app.post("/api/v1/report/generate")
async def report_generate(req: ReportGenerateRequest):
    report = await generate_report(req)
    return ApiResponse(code=0, message="ok", data=report.model_dump())
