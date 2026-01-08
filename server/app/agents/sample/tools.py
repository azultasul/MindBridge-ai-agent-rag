import json
from datetime import datetime

import httpx
from langchain_core.tools import tool

from app.core.config import settings


@tool
def web_search_tool(query: str) -> str:
    """Search the web for up-to-date information."""
    if not settings.TAVILY_API_KEY:
        return "검색 실패: TAVILY_API_KEY가 설정되지 않았습니다."

    url = "https://api.tavily.com/search"
    payload = {
        "api_key": settings.TAVILY_API_KEY,
        "query": query,
        "search_depth": "basic",
        "max_results": 3,
    }

    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()

        results_text = f"검색 결과 for '{query}':\n\n"
        for i, result in enumerate(data.get("results", [])[:3], 1):
            results_text += f"{i}. {result.get('title')}\n"
            results_text += f"   {result.get('content', '')[:150]}...\n\n"

        if data.get("answer"):
            results_text += f"요약: {data.get('answer')}\n"

        return results_text

    except Exception as exc:
        return f"검색 실패: {exc}"


@tool
def calculate_tool(expression: str) -> str:
    """Perform a safe math calculation."""
    try:
        allowed_names = {"abs": abs, "round": round, "pow": pow}
        result = eval(expression, {"__builtins__": {}}, allowed_names)
        return json.dumps(
            {
                "expression": expression,
                "result": result,
            },
            ensure_ascii=False,
        )
    except Exception as exc:
        return json.dumps({"error": f"계산 실패: {exc}"}, ensure_ascii=False)


@tool
def get_current_time_tool() -> str:
    """Return the current date and time."""
    now = datetime.now()
    return json.dumps(
        {
            "datetime": now.strftime("%Y-%m-%d %H:%M:%S"),
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "day_of_week": now.strftime("%A"),
        },
        ensure_ascii=False,
    )


langchain_tools = [web_search_tool, calculate_tool, get_current_time_tool]
