import json
from typing import List

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

from app.core.config import settings


llm = ChatOpenAI(
    model="gpt-4.1-nano",
    temperature=0,
    api_key=settings.OPENAI_API_KEY,
)


@tool
def extract_topics_tool(conversation: str) -> str:
    """대화 내용에서 논의된 주요 주제들을 추출합니다.

    Args:
        conversation: 사용자와 챗봇의 대화 내용 (문자열)

    Returns:
        추출된 주제 목록 (JSON 형식)
    """
    prompt = f"""
다음 대화에서 논의된 주요 주제들을 추출해주세요.
각 주제는 명확하고 간결하게 작성해주세요.

대화 내용:
{conversation}

출력 형식 (JSON):
{{"topics": ["주제1", "주제2", "주제3"]}}
"""
    try:
        response = llm.invoke(prompt)
        content = response.content.strip()
        # JSON 파싱 시도
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        return content
    except Exception as e:
        return json.dumps({"error": f"주제 추출 실패: {str(e)}"}, ensure_ascii=False)


@tool
def summarize_dialogue_tool(conversation: str, topics: str) -> str:
    """주제별로 대화 내용을 요약합니다.

    Args:
        conversation: 사용자와 챗봇의 대화 내용
        topics: 추출된 주제 목록 (JSON 문자열)

    Returns:
        주제별 요약 결과 (JSON 형식)
    """
    prompt = f"""
다음 대화를 주제별로 요약해주세요.

주제 목록:
{topics}

대화 내용:
{conversation}

각 주제에 대해:
1. 핵심 논의 내용을 3-5개의 bullet point로 정리
2. 결론이나 합의된 내용이 있다면 명시
3. 추가 조치가 필요한 사항이 있다면 포함

출력 형식 (JSON):
{{
    "summaries": [
        {{
            "topic": "주제명",
            "key_points": ["포인트1", "포인트2", "포인트3"],
            "conclusion": "결론 (있는 경우)",
            "action_items": ["액션 아이템 (있는 경우)"]
        }}
    ],
    "overall_summary": "전체 대화 한줄 요약"
}}
"""
    try:
        response = llm.invoke(prompt)
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        return content
    except Exception as e:
        return json.dumps({"error": f"요약 생성 실패: {str(e)}"}, ensure_ascii=False)


@tool
def format_for_notion_tool(summary_json: str) -> str:
    """요약 결과를 Notion 저장 형식으로 변환합니다.

    Args:
        summary_json: 주제별 요약 결과 (JSON 문자열)

    Returns:
        Notion 블록 형식의 문서 구조 (JSON)
    """
    try:
        data = json.loads(summary_json)
        blocks = []

        # 전체 요약 헤딩
        if "overall_summary" in data:
            blocks.append({
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [{"type": "text", "text": {"content": "대화 요약"}}]
                }
            })
            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": data["overall_summary"]}}]
                }
            })

        # 주제별 Toggle 블록
        for summary in data.get("summaries", []):
            toggle_children = []

            # 핵심 포인트
            for point in summary.get("key_points", []):
                toggle_children.append({
                    "object": "block",
                    "type": "bulleted_list_item",
                    "bulleted_list_item": {
                        "rich_text": [{"type": "text", "text": {"content": point}}]
                    }
                })

            # 결론
            if summary.get("conclusion"):
                toggle_children.append({
                    "object": "block",
                    "type": "callout",
                    "callout": {
                        "rich_text": [{"type": "text", "text": {"content": f"결론: {summary['conclusion']}"}}],
                        "icon": {"emoji": "💡"}
                    }
                })

            # 액션 아이템
            for action in summary.get("action_items", []):
                toggle_children.append({
                    "object": "block",
                    "type": "to_do",
                    "to_do": {
                        "rich_text": [{"type": "text", "text": {"content": action}}],
                        "checked": False
                    }
                })

            blocks.append({
                "object": "block",
                "type": "toggle",
                "toggle": {
                    "rich_text": [{"type": "text", "text": {"content": summary["topic"]}}],
                    "children": toggle_children
                }
            })

        return json.dumps({"blocks": blocks}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": f"포맷 변환 실패: {str(e)}"}, ensure_ascii=False)


def messages_to_conversation_string(messages: List[BaseMessage]) -> str:
    """BaseMessage 리스트를 대화 문자열로 변환합니다."""
    lines = []
    for msg in messages:
        if isinstance(msg, HumanMessage):
            lines.append(f"사용자: {msg.content}")
        elif isinstance(msg, AIMessage):
            lines.append(f"챗봇: {msg.content}")
        else:
            lines.append(f"시스템: {msg.content}")
    return "\n".join(lines)


def format_summary_to_markdown(summary_json: str) -> str:
    """요약 결과를 마크다운 형식으로 변환합니다.

    Args:
        summary_json: 주제별 요약 결과 (JSON 문자열)

    Returns:
        마크다운 형식의 요약 문서
    """
    try:
        data = json.loads(summary_json)
        lines = []

        # 제목
        lines.append("# 대화 요약")
        lines.append("")

        # 전체 요약
        if "overall_summary" in data:
            lines.append(f"> {data['overall_summary']}")
            lines.append("")

        # 주제별 요약
        for summary in data.get("summaries", []):
            lines.append(f"## {summary['topic']}")
            lines.append("")

            # 핵심 포인트
            if summary.get("key_points"):
                lines.append("### 핵심 내용")
                for point in summary["key_points"]:
                    lines.append(f"- {point}")
                lines.append("")

            # 결론
            if summary.get("conclusion"):
                lines.append("### 결론")
                lines.append(f"{summary['conclusion']}")
                lines.append("")

            # 액션 아이템
            if summary.get("action_items"):
                lines.append("### 액션 아이템")
                for action in summary["action_items"]:
                    lines.append(f"- [ ] {action}")
                lines.append("")

        return "\n".join(lines)
    except json.JSONDecodeError as e:
        return f"# 오류\n\n요약 데이터 파싱 실패: {str(e)}"


__all__ = [
    "extract_topics_tool",
    "summarize_dialogue_tool",
    "format_for_notion_tool",
    "format_summary_to_markdown",
    "messages_to_conversation_string",
]
