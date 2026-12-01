from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ApiResponse(BaseModel):
    code: int = 0
    message: str = "ok"
    data: object | None = None


class QuestionOption(BaseModel):
    key: str = Field(min_length=1, max_length=4)
    text: str = Field(min_length=1)


class Question(BaseModel):
    id: str = Field(min_length=1)
    type: Literal["single", "multiple", "judge"]
    stem: str = Field(min_length=1)
    options: list[QuestionOption]
    answer: list[str] = Field(min_length=1)
    explanation: str = Field(min_length=1)
    knowledge_point: str = Field(min_length=1)
    difficulty: Literal["easy", "medium", "hard"]

    @model_validator(mode="after")
    def validate_answers(self):
        keys = [option.key for option in self.options]
        if len(set(keys)) != len(keys):
            raise ValueError("option keys must be unique")
        if any(answer not in keys for answer in self.answer):
            raise ValueError("answer keys must exist in options")
        if len(set(self.answer)) != len(self.answer):
            raise ValueError("answer keys must be unique")
        if self.type in {"single", "judge"} and len(self.answer) != 1:
            raise ValueError("single and judge questions require one answer")
        if self.type == "multiple" and len(self.answer) < 2:
            raise ValueError("multiple questions require at least two answers")
        return self


class QuizOutput(BaseModel):
    title: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    questions: list[Question] = Field(min_length=3, max_length=10)


class QuizGenerateRequest(BaseModel):
    user_input: str = Field(min_length=1, max_length=2000)
    question_count: int = Field(default=5, ge=3, le=10)
    difficulty: Literal["easy", "medium", "hard", "mixed"] = "mixed"
    generate_images: bool = False


class QuizGenerateResponse(BaseModel):
    quiz_id: str
    title: str
    summary: str
    questions: list[Question]
    image_notice: str | None = None
    completion_ticket: str | None = None


class QuizSnapshot(BaseModel):
    quiz_id: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=255)
    summary: str = Field(min_length=1)
    questions: list[Question] = Field(min_length=3, max_length=10)


class AnswerSubmission(BaseModel):
    model_config = ConfigDict(extra="ignore")

    question_id: str = Field(min_length=1)
    selected_answers: list[str] = Field(min_length=1)
    duration_ms: int = Field(ge=0)


class WechatLoginRequest(BaseModel):
    code: str = Field(min_length=1, max_length=256)


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=512)


class TokenData(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["Bearer"] = "Bearer"
    expires_in: int
    user: "UserProfile"


class UserProfile(BaseModel):
    id: str
    created_at: datetime
    total_xp: int
    completed_quiz_count: int


class HistoryCompletionRequest(BaseModel):
    completion_ticket: str = Field(min_length=1, max_length=2048)
    quiz: QuizSnapshot
    answer_records: list[AnswerSubmission] = Field(min_length=3, max_length=10)
    report: "ReportGenerateResponse"


class HistorySummary(BaseModel):
    id: str
    quiz_id: str
    title: str
    completed_at: datetime
    question_count: int
    correct_count: int
    accuracy: int
    xp_awarded: int


class HistoryDetail(HistorySummary):
    questions: list[Question]
    answer_records: list[AnswerRecord]
    report: "ReportGenerateResponse"


class HistoryPage(BaseModel):
    items: list[HistorySummary]
    next_cursor: str | None = None


class AnswerRecord(BaseModel):
    question_id: str = Field(min_length=1)
    selected_answers: list[str]
    is_correct: bool
    duration_ms: int = Field(ge=0)


class ReportGenerateRequest(BaseModel):
    quiz_id: str = Field(min_length=1)
    topic: str = Field(min_length=1)
    summary: str | None = None
    questions: list[Question]
    answer_records: list[AnswerRecord]
    completion_ticket: str | None = Field(default=None, max_length=2048)


class ReportOutput(BaseModel):
    accuracy: int = Field(ge=0, le=100)
    mastered_points: list[str]
    weak_points: list[str]
    three_line_summary: list[str] = Field(min_length=1)
    advice: list[str]
    share_quote: str = Field(min_length=1)


class ReportGenerateResponse(BaseModel):
    accuracy: int = Field(ge=0, le=100)
    mastered_points: list[str]
    weak_points: list[str]
    three_line_summary: list[str]
    advice: list[str]
    share_quote: str


class QuizTaskStatus(BaseModel):
    task_id: str
    status: Literal["pending", "running", "completed", "failed"]
    result: QuizGenerateResponse | None = None
    error_message: str | None = None


TokenData.model_rebuild()
HistoryCompletionRequest.model_rebuild()
HistoryDetail.model_rebuild()
