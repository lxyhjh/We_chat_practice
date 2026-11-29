import os

from langchain_core.prompts import ChatPromptTemplate
from langchain_deepseek import ChatDeepSeek

from app.config import get_settings
from app.models import QuizOutput, ReportOutput


QUIZ_SYSTEM = """你是一名专业的学习教练。
根据用户主题和可选参考资料生成适合微信小程序闯关的题目。
必须只返回结构化数据，题目不能重复，答案必须与选项一致，讲解清晰准确。"""

QUIZ_PROMPT = ChatPromptTemplate.from_messages([
    ("system", QUIZ_SYSTEM),
    ("human", """学习主题：{user_input}
题目数量：{question_count}
难度：{difficulty}
参考资料：{search_context}

请覆盖核心概念、易错点和应用场景。"""),
])

REPORT_SYSTEM = """你是一名学习复盘教练。
根据真实答题记录生成鼓励式但具体的复盘报告。
不得自行编造正确率；后端已经提供准确率。"""

REPORT_PROMPT = ChatPromptTemplate.from_messages([
    ("system", REPORT_SYSTEM),
    ("human", """主题：{topic}
题目：{questions}
答题记录：{answer_records}
计分摘要：{score_summary}
准确率：{accuracy}

请生成掌握点、薄弱点、三句知识总结、建议和分享金句。"""),
])


def create_chat_model(temperature: float = 0.4) -> ChatDeepSeek:
    settings = get_settings()
    if settings.deepseek_api_key:
        os.environ["DEEPSEEK_API_KEY"] = settings.deepseek_api_key
    return ChatDeepSeek(
        model=settings.deepseek_model,
        api_key=settings.deepseek_api_key or None,
        temperature=temperature,
        max_retries=2,
        timeout=60,
    )


async def generate_quiz_model(
    user_input: str,
    question_count: int,
    difficulty: str,
    search_context: str,
) -> QuizOutput:
    model = create_chat_model(0.4)
    chain = QUIZ_PROMPT | model.with_structured_output(QuizOutput)
    return await chain.ainvoke({
        "user_input": user_input,
        "question_count": question_count,
        "difficulty": difficulty,
        "search_context": search_context or "无联网参考资料",
    })


async def generate_report_model(
    topic: str,
    questions: list,
    answer_records: list,
    score_summary: dict,
) -> ReportOutput:
    model = create_chat_model(0.5)
    chain = REPORT_PROMPT | model.with_structured_output(ReportOutput)
    return await chain.ainvoke({
        "topic": topic,
        "questions": [question.model_dump() for question in questions],
        "answer_records": [record.model_dump() for record in answer_records],
        "score_summary": score_summary,
        "accuracy": score_summary["accuracy"],
    })
