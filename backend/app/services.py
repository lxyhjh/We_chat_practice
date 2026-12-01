import asyncio
import uuid

from app.llm import generate_quiz_model, generate_report_model
from app.completion import (
    CompletionTicketConfigurationError,
    issue_completion_ticket,
    verify_answer_submissions,
    verify_completion_ticket,
)
from app.models import (
    AnswerRecord,
    AnswerSubmission,
    QuizGenerateRequest,
    QuizGenerateResponse,
    QuizSnapshot,
    QuizTaskStatus,
    ReportGenerateRequest,
    ReportGenerateResponse,
)
from app.scoring import compute_score_summary
from app.search import fetch_search_context


_tasks: dict[str, dict] = {}


def _validate_generated_quiz(quiz_output) -> None:
    stems = [question.stem.strip() for question in quiz_output.questions]
    if len(set(stems)) != len(stems):
        raise ValueError("generated quiz contains duplicate questions")


def _create_quiz_response(quiz_output) -> QuizGenerateResponse:
    quiz_id = f"quiz_{uuid.uuid4().hex[:12]}"
    snapshot = QuizSnapshot(
        quiz_id=quiz_id,
        title=quiz_output.title,
        summary=quiz_output.summary,
        questions=quiz_output.questions,
    )
    try:
        completion_ticket = issue_completion_ticket(snapshot)
    except CompletionTicketConfigurationError:
        completion_ticket = None
    return QuizGenerateResponse(
        quiz_id=quiz_id,
        title=quiz_output.title,
        summary=quiz_output.summary,
        questions=quiz_output.questions,
        completion_ticket=completion_ticket,
    )


def generate_quiz_sync(req: QuizGenerateRequest) -> QuizGenerateResponse:
    raise RuntimeError("use async generation in MVP")


def generate_quiz_async(req: QuizGenerateRequest) -> str:
    task_id = f"task_{uuid.uuid4().hex[:12]}"
    _tasks[task_id] = {
        "task_id": task_id,
        "status": "pending",
        "result": None,
        "error_message": None,
    }
    asyncio.create_task(_run_quiz_task(task_id, req))
    return task_id


async def _run_quiz_task(task_id: str, req: QuizGenerateRequest) -> None:
    _tasks[task_id]["status"] = "running"
    try:
        search_context = await fetch_search_context(req.user_input)
        quiz_output = await generate_quiz_model(
            user_input=req.user_input,
            question_count=req.question_count,
            difficulty=req.difficulty,
            search_context=search_context,
        )
        _validate_generated_quiz(quiz_output)
        result = _create_quiz_response(quiz_output)
        _tasks[task_id]["status"] = "completed"
        _tasks[task_id]["result"] = result
    except Exception as exc:
        _tasks[task_id]["status"] = "failed"
        _tasks[task_id]["error_message"] = str(exc)[:500]


async def generate_quiz(req: QuizGenerateRequest) -> QuizGenerateResponse:
    search_context = await fetch_search_context(req.user_input)
    quiz_output = await generate_quiz_model(
        user_input=req.user_input,
        question_count=req.question_count,
        difficulty=req.difficulty,
        search_context=search_context,
    )
    _validate_generated_quiz(quiz_output)
    return _create_quiz_response(quiz_output)


def get_quiz_task_status(task_id: str) -> dict:
    task = _tasks.get(task_id)
    if task is None:
        raise KeyError(task_id)
    return task


async def generate_report(req: ReportGenerateRequest):
    answer_records = req.answer_records
    if req.completion_ticket:
        snapshot = QuizSnapshot(
            quiz_id=req.quiz_id,
            title=req.topic,
            summary=req.summary or "",
            questions=req.questions,
        )
        verify_completion_ticket(req.completion_ticket, snapshot)
        answer_records = [
            AnswerRecord(**record)
            for record in verify_answer_submissions(
                snapshot,
                [
                    AnswerSubmission(
                        question_id=record.question_id,
                        selected_answers=record.selected_answers,
                        duration_ms=record.duration_ms,
                    )
                    for record in req.answer_records
                ],
            )
        ]
    score_summary = compute_score_summary(answer_records)
    try:
        report = await generate_report_model(
            topic=req.topic,
            questions=req.questions,
            answer_records=answer_records,
            score_summary=score_summary,
        )
        report.accuracy = score_summary["accuracy"]
        return report
    except Exception:
        fallback_points = sorted(
            {question.knowledge_point for question in req.questions},
            key=str.lower,
        )
        mastered = [
            question.knowledge_point
            for question in req.questions
            if any(
                record.question_id == question.id and record.is_correct
                for record in answer_records
            )
        ]
        weak = [
            question.knowledge_point
            for question in req.questions
            if any(
                record.question_id == question.id and not record.is_correct
                for record in answer_records
            )
        ]
        from app.models import ReportOutput

        return ReportOutput(
            accuracy=score_summary["accuracy"],
            mastered_points=list(dict.fromkeys(mastered)),
            weak_points=list(dict.fromkeys(weak)),
            three_line_summary=[
                f"本次答对 {score_summary['correct']} 题。",
                f"本次答错 {score_summary['wrong']} 题。",
                "复习薄弱知识点可以提升掌握度。",
            ],
            advice=["先复习错题解析，再用相同主题重做一次。"],
            share_quote="今天又完成了一次知识闯关。",
        )
