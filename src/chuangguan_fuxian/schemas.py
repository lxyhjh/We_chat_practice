from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

OptionId = Literal["A", "B", "C", "D"]


class GenerateQuizRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    content: str = Field(min_length=10, max_length=12000)


class QuizOption(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: OptionId
    text: str = Field(min_length=1, max_length=300)


class QuizQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str
    question: str = Field(min_length=1, max_length=500)
    options: list[QuizOption] = Field(min_length=4, max_length=4)
    correct_option_id: OptionId
    explanation: str = Field(min_length=1, max_length=1200)

    @model_validator(mode="after")
    def validate_option_ids(self) -> "QuizQuestion":
        option_ids = [option.id for option in self.options]
        if option_ids != ["A", "B", "C", "D"]:
            raise ValueError("Options must use the IDs A, B, C, and D in order")
        return self


class QuizResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    questions: list[QuizQuestion] = Field(min_length=5, max_length=5)


class GeneratedQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=500)
    options: list[str] = Field(min_length=4, max_length=4)
    answer_index: int = Field(ge=0, le=3)
    explanation: str = Field(min_length=1, max_length=1200)

    @field_validator("options")
    @classmethod
    def validate_unique_options(cls, options: list[str]) -> list[str]:
        if len({option.casefold() for option in options}) != 4:
            raise ValueError("All four options must be distinct")
        return options


class GeneratedQuiz(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    questions: list[GeneratedQuestion] = Field(min_length=5, max_length=5)

    @model_validator(mode="after")
    def validate_unique_questions(self) -> "GeneratedQuiz":
        questions = [question.question.casefold() for question in self.questions]
        if len(set(questions)) != 5:
            raise ValueError("Questions must be distinct")
        return self
