import json
from types import SimpleNamespace

import pytest
from httpx2 import Request
from openai import APITimeoutError, OpenAIError

from chuangguan_fuxian.quiz import (
    InvalidQuizOutput,
    ModelProviderError,
    ModelProviderNotConfigured,
    ModelProviderTimeout,
    OpenAIQuizGenerator,
)
from chuangguan_fuxian.settings import Settings


def make_model_output(question_count: int = 5) -> dict[str, object]:
    return {
        "questions": [
            {
                "question": f"问题 {index + 1}",
                "options": ["选项 A", "选项 B", "选项 C", "选项 D"],
                "answer_index": 1,
                "explanation": "解析应能由给定资料支持。",
            }
            for index in range(question_count)
        ]
    }


class FakeCompletions:
    def __init__(self, content: str | None):
        self.content = content
        self.request: dict[str, object] | None = None

    async def create(self, **request: object) -> SimpleNamespace:
        self.request = request
        message = SimpleNamespace(content=self.content)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class FakeClient:
    def __init__(self, content: str | None):
        self.completions = FakeCompletions(content)
        self.chat = SimpleNamespace(completions=self.completions)


class FailingCompletions:
    def __init__(self, error: Exception):
        self.error = error

    async def create(self, **_: object) -> SimpleNamespace:
        raise self.error


class FailingClient:
    def __init__(self, error: Exception):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=FailingCompletions(error).create))


@pytest.mark.anyio
async def test_generator_requests_five_questions_from_only_provided_source() -> None:
    source_text = "叶绿体中的叶绿素吸收光能，驱动光反应并为后续反应提供能量。"
    client = FakeClient(json.dumps(make_model_output(), ensure_ascii=False))
    generator = OpenAIQuizGenerator(
        Settings(
            ai_base_url="https://example.test/v1",
            ai_api_key="test-key",
            ai_model="test-model",
        ),
        client=client,
    )

    quiz = await generator.generate(source_text)

    assert len(quiz.questions) == 5
    assert quiz.questions[0].id == "q1"
    assert quiz.questions[0].options[1].id == "B"
    assert quiz.questions[0].correct_option_id == "B"
    assert source_text in str(client.completions.request["messages"])
    assert client.completions.request["model"] == "test-model"


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("error", "expected_error"),
    [
        (
            APITimeoutError(request=Request("POST", "https://example.test/v1/chat/completions")),
            ModelProviderTimeout,
        ),
        (OpenAIError("upstream failure"), ModelProviderError),
    ],
)
async def test_generator_maps_provider_errors(
    error: Exception,
    expected_error: type[Exception],
) -> None:
    generator = OpenAIQuizGenerator(
        Settings(ai_api_key="test-key", ai_base_url="https://example.test/v1", ai_model="test-model"),
        client=FailingClient(error),
    )

    with pytest.raises(expected_error):
        await generator.generate("足够长的资料内容，用于检验供应商错误处理。")


@pytest.mark.anyio
@pytest.mark.parametrize(
    "content",
    [
        "not json",
        json.dumps(make_model_output(question_count=4)),
        json.dumps({**make_model_output(), "questions": [*make_model_output()["questions"][:4], {
            "question": "答案越界",
            "options": ["A", "B", "C", "D"],
            "answer_index": 4,
            "explanation": "解析",
        }]}),
        "",
        None,
    ],
)
async def test_generator_rejects_malformed_model_output(content: str | None) -> None:
    generator = OpenAIQuizGenerator(
        Settings(ai_api_key="test-key", ai_base_url="https://example.test/v1", ai_model="test-model"),
        client=FakeClient(content),
    )

    with pytest.raises(InvalidQuizOutput):
        await generator.generate("足够长的资料内容，用于检验输出校验流程。")


@pytest.mark.anyio
async def test_generator_rejects_duplicate_options() -> None:
    result = make_model_output()
    first_question = result["questions"][0]
    assert isinstance(first_question, dict)
    first_question["options"] = ["重复", "重复", "其他", "末项"]
    generator = OpenAIQuizGenerator(
        Settings(ai_api_key="test-key", ai_base_url="https://example.test/v1", ai_model="test-model"),
        client=FakeClient(json.dumps(result, ensure_ascii=False)),
    )

    with pytest.raises(InvalidQuizOutput):
        await generator.generate("足够长的资料内容，用于检验输出校验流程。")


@pytest.mark.anyio
async def test_generator_fails_explicitly_when_provider_is_not_configured() -> None:
    generator = OpenAIQuizGenerator(Settings(), client=FakeClient("{}"))

    with pytest.raises(ModelProviderNotConfigured):
        await generator.generate("足够长的资料内容，用于检验配置检查。")


@pytest.mark.anyio
async def test_generator_rejects_malformed_provider_url_before_network_call() -> None:
    generator = OpenAIQuizGenerator(
        Settings(ai_api_key="test-key", ai_base_url="not-a-url", ai_model="test-model"),
        client=FakeClient("{}"),
    )

    with pytest.raises(ModelProviderNotConfigured):
        await generator.generate("足够长的资料内容，用于检验配置检查。")
