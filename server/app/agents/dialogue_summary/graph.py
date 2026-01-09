import json
import operator
from functools import lru_cache
from typing import Annotated, Literal, Sequence, TypedDict

from langchain_core.messages import BaseMessage, SystemMessage, AIMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

from app.agents.dialogue_summary.tools import (
    extract_topics_tool,
    summarize_dialogue_tool,
    format_for_notion_tool,
    format_summary_to_markdown,
    messages_to_conversation_string,
)
from app.core.config import settings


class DialogueSummaryState(TypedDict):
    """대화 요약 에이전트의 상태 정의"""
    messages: Annotated[Sequence[BaseMessage], operator.add]
    conversation_text: str  # 요약할 대화 내용
    topics: str  # 추출된 주제 (JSON)
    summary: str  # 주제별 요약 (JSON)
    notion_blocks: str  # Notion 블록 형식
    markdown: str  # 마크다운 형식
    current_step: str  # 현재 처리 단계


llm = ChatOpenAI(
    model="gpt-4.1-nano",
    temperature=0,
    api_key=settings.OPENAI_API_KEY,
)

tools = [extract_topics_tool, summarize_dialogue_tool, format_for_notion_tool]
llm_with_tools = llm.bind_tools(tools)


SYSTEM_PROMPT = """
당신은 대화 요약 전문가입니다. 사용자와 챗봇이 나눈 대화를 분석하여 주제별로 정리하고 요약합니다.

작업 순서:
1. extract_topics_tool로 대화에서 주요 주제를 추출
2. summarize_dialogue_tool로 주제별 요약 생성
3. format_for_notion_tool로 Notion 저장 형식으로 변환

항상 도구를 사용하여 체계적으로 요약을 진행하세요.
""".strip()


def extract_topics_node(state: DialogueSummaryState) -> dict:
    """대화에서 주제를 추출하는 노드"""
    conversation = state.get("conversation_text", "")
    if not conversation and state.get("messages"):
        conversation = messages_to_conversation_string(state["messages"])

    result = extract_topics_tool.invoke({"conversation": conversation})

    return {
        "topics": result,
        "conversation_text": conversation,
        "current_step": "topics_extracted",
    }


def summarize_node(state: DialogueSummaryState) -> dict:
    """주제별 요약을 생성하는 노드"""
    conversation = state.get("conversation_text", "")
    topics = state.get("topics", "")

    result = summarize_dialogue_tool.invoke({
        "conversation": conversation,
        "topics": topics,
    })

    return {
        "summary": result,
        "current_step": "summarized",
    }


def format_node(state: DialogueSummaryState) -> dict:
    """Notion 형식과 마크다운으로 변환하는 노드"""
    summary = state.get("summary", "")

    notion_result = format_for_notion_tool.invoke({"summary_json": summary})
    markdown_result = format_summary_to_markdown(summary)

    # 최종 응답 메시지 생성
    try:
        summary_data = json.loads(summary)
        overall = summary_data.get("overall_summary", "요약 완료")
        topics_list = [s["topic"] for s in summary_data.get("summaries", [])]
        response_msg = f"대화 요약이 완료되었습니다.\n\n**전체 요약**: {overall}\n\n**논의된 주제**: {', '.join(topics_list)}"
    except json.JSONDecodeError:
        response_msg = "대화 요약이 완료되었습니다."

    return {
        "notion_blocks": notion_result,
        "markdown": markdown_result,
        "current_step": "formatted",
        "messages": [AIMessage(content=response_msg)],
    }


def should_continue(state: DialogueSummaryState) -> Literal["summarize", "format", "end"]:
    """다음 단계 결정"""
    step = state.get("current_step", "")

    if step == "topics_extracted":
        return "summarize"
    elif step == "summarized":
        return "format"
    else:
        return "end"


def build_graph() -> StateGraph:
    """대화 요약 에이전트 그래프 생성"""
    workflow = StateGraph(DialogueSummaryState)

    # 노드 추가
    workflow.add_node("extract_topics", extract_topics_node)
    workflow.add_node("summarize", summarize_node)
    workflow.add_node("format", format_node)

    # 진입점 설정
    workflow.set_entry_point("extract_topics")

    # 조건부 엣지 설정
    workflow.add_conditional_edges(
        "extract_topics",
        should_continue,
        {
            "summarize": "summarize",
            "format": "format",
            "end": END,
        },
    )
    workflow.add_conditional_edges(
        "summarize",
        should_continue,
        {
            "summarize": "summarize",
            "format": "format",
            "end": END,
        },
    )
    workflow.add_edge("format", END)

    return workflow.compile()


@lru_cache(maxsize=1)
def get_graph():
    """컴파일된 그래프 인스턴스 반환 (캐시됨)"""
    return build_graph()


__all__ = ["DialogueSummaryState", "build_graph", "get_graph"]
