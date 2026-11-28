from fastapi.testclient import TestClient

from chuangguan_fuxian.api import create_app
from chuangguan_fuxian.schemas import QuizOption, QuizQuestion, QuizResponse
from chuangguan_fuxian.quiz import (
    InvalidQuizOutput,
    ModelProviderError,
    ModelProviderNotConfigured,
    ModelProviderTimeout,
)


class FakeGenerator:
    def __init__(self, result: QuizResponse | None = None, error: Exception | None = None):
        self.result = result or make_quiz()
        self.error = error
        self.inputs: list[str] = []
        self.closed = False

    async def generate(self, source_text: str) -> QuizResponse:
        self.inputs.append(source_text)
        if self.error is not None:
            raise self.error
        return self.result

    async def aclose(self) -> None:
        self.closed = True


def make_quiz() -> QuizResponse:
    return QuizResponse(
        questions=[
            QuizQuestion(
                id=f"q{index + 1}",
                question=f"问题 {index + 1}",
                options=[
                    QuizOption(id="A", text="选项 A"),
                    QuizOption(id="B", text="选项 B"),
                    QuizOption(id="C", text="选项 C"),
                    QuizOption(id="D", text="选项 D"),
                ],
                correct_option_id="B",
                explanation="这是基于资料的解析。",
            )
            for index in range(5)
        ]
    )


def test_generate_quiz_returns_five_valid_questions_and_trims_input() -> None:
    generator = FakeGenerator()
    client = TestClient(create_app(generator))

    response = client.post(
        "/api/quiz/generate",
        json={"content": "  光合作用将光能转化为化学能，并利用二氧化碳和水合成有机物。  "},
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["questions"]) == 5
    assert data["questions"][0]["correct_option_id"] == "B"
    assert [option["id"] for option in data["questions"][0]["options"]] == ["A", "B", "C", "D"]
    assert generator.inputs == ["光合作用将光能转化为化学能，并利用二氧化碳和水合成有机物。"]


def test_health_endpoint_reports_service_status() -> None:
    generator = FakeGenerator()

    with TestClient(create_app(generator)) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert generator.closed


def test_short_or_blank_content_is_rejected_without_calling_generator() -> None:
    generator = FakeGenerator()
    client = TestClient(create_app(generator))

    short_response = client.post("/api/quiz/generate", json={"content": "太短"})
    blank_response = client.post("/api/quiz/generate", json={"content": "          "})

    assert short_response.status_code == 422
    assert blank_response.status_code == 422
    assert generator.inputs == []


def test_missing_content_is_rejected_without_calling_generator() -> None:
    generator = FakeGenerator()
    client = TestClient(create_app(generator))

    response = client.post("/api/quiz/generate", json={})

    assert response.status_code == 422
    assert generator.inputs == []


def test_oversized_content_is_rejected() -> None:
    client = TestClient(create_app(FakeGenerator()))

    response = client.post("/api/quiz/generate", json={"content": "学" * 12001})

    assert response.status_code == 422


def test_provider_failures_are_reported_with_actionable_statuses() -> None:
    cases = [
        (ModelProviderNotConfigured("missing config"), 503),
        (ModelProviderTimeout("timed out"), 504),
        (InvalidQuizOutput("invalid model output"), 502),
        (ModelProviderError("upstream failed"), 502),
    ]

    for error, expected_status in cases:
        client = TestClient(create_app(FakeGenerator(error=error)))
        response = client.post(
            "/api/quiz/generate",
            json={"content": "这是一段长度足够用于测试的学习材料。"},
        )

        assert response.status_code == expected_status
        assert response.json()["detail"]
