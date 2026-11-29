from app.config import get_settings


async def fetch_search_context(user_input: str) -> str:
    settings = get_settings()
    if not settings.enable_web_search or not settings.tavily_api_key:
        return ""

    try:
        from langchain_tavily import TavilySearch

        tool = TavilySearch(
            tavily_api_key=settings.tavily_api_key,
            max_results=3,
            topic="general",
        )
        result = await tool.ainvoke({"query": user_input})
        if isinstance(result, list):
            texts = []
            for item in result:
                if isinstance(item, dict):
                    texts.append(str(item.get("content") or item.get("title") or ""))
                else:
                    texts.append(str(item))
            context = "\n".join(texts)
        else:
            context = str(result)
        return context[:3000]
    except Exception:
        return ""
