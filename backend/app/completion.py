import base64
import hashlib
import hmac
import json
import time

from app.config import get_settings
from app.models import AnswerSubmission, QuizSnapshot


class CompletionTicketError(ValueError):
    pass


class CompletionTicketConfigurationError(RuntimeError):
    pass


class AnswerSubmissionError(CompletionTicketError):
    pass


def _secret() -> bytes:
    value = get_settings().completion_ticket_secret
    if len(value.encode("utf-8")) < 32:
        raise CompletionTicketConfigurationError(
            "completion ticket secret is not configured"
        )
    return value.encode("utf-8")


def _canonical_quiz(quiz: QuizSnapshot | dict) -> bytes:
    snapshot = quiz if isinstance(quiz, QuizSnapshot) else QuizSnapshot.model_validate(quiz)
    payload = snapshot.model_dump(mode="json")
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def issue_completion_ticket(quiz: QuizSnapshot | dict) -> str:
    snapshot = quiz if isinstance(quiz, QuizSnapshot) else QuizSnapshot.model_validate(quiz)
    expires_at = int(time.time()) + get_settings().completion_ticket_hours * 3600
    quiz_digest = hashlib.sha256(_canonical_quiz(snapshot)).hexdigest()
    message = f"{snapshot.quiz_id}.{expires_at}.{quiz_digest}".encode("ascii")
    signature = hmac.new(_secret(), message, hashlib.sha256).hexdigest()
    token = message.decode("ascii") + "." + signature
    return base64.urlsafe_b64encode(token.encode("ascii")).decode("ascii").rstrip("=")


def verify_completion_ticket(ticket: str, quiz: QuizSnapshot | dict) -> None:
    try:
        token = base64.urlsafe_b64decode(ticket + "=" * (-len(ticket) % 4)).decode("ascii")
        quiz_id, expiry, expected_digest, signature = token.split(".", 3)
        expires_at = int(expiry)
    except (ValueError, UnicodeDecodeError) as exc:
        raise CompletionTicketError("闯关凭证无效") from exc

    if expires_at <= int(time.time()):
        raise CompletionTicketError("闯关凭证已过期")

    snapshot = quiz if isinstance(quiz, QuizSnapshot) else QuizSnapshot.model_validate(quiz)
    digest = hashlib.sha256(_canonical_quiz(snapshot)).hexdigest()
    if quiz_id != snapshot.quiz_id or not hmac.compare_digest(digest, expected_digest):
        raise CompletionTicketError("闯关内容与凭证不一致")

    message = f"{quiz_id}.{expiry}.{expected_digest}".encode("ascii")
    expected_signature = hmac.new(_secret(), message, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected_signature):
        raise CompletionTicketError("闯关凭证无效")


def verify_answer_submissions(
    quiz: QuizSnapshot,
    submissions: list[AnswerSubmission],
):
    questions_by_id = {question.id: question for question in quiz.questions}
    answers_by_id = {record.question_id: record for record in submissions}
    if len(answers_by_id) != len(submissions):
        raise AnswerSubmissionError("答题记录包含重复题目")
    if set(answers_by_id) != set(questions_by_id):
        raise AnswerSubmissionError("答题记录与题库不匹配")

    verified = []
    for question in quiz.questions:
        submission = answers_by_id[question.id]
        selected = submission.selected_answers
        option_keys = {option.key for option in question.options}
        if not selected or len(selected) != len(set(selected)):
            raise AnswerSubmissionError("所选答案无效")
        if not set(selected).issubset(option_keys):
            raise AnswerSubmissionError("所选答案不属于该题选项")
        is_correct = (
            len(selected) == len(question.answer)
            and set(selected) == set(question.answer)
        )
        verified.append({
            "question_id": question.id,
            "selected_answers": selected,
            "is_correct": is_correct,
            "duration_ms": submission.duration_ms,
        })
    return verified
