import json

from fastapi import APIRouter, HTTPException

from app.agents.dialogue_summary import get_graph
from app.api.schemas.dialogue_summary import (
    DialogueSummaryRequest,
    DialogueSummaryResponse,
)

router = APIRouter(prefix="/api/v1/dialogue-summary", tags=["dialogue-summary"])

@router.post("/summarize", response_model=DialogueSummaryResponse)
def summarize_dialogue(request: DialogueSummaryRequest):
    """대화 내용을 요약하여 마크다운 형식으로 반환합니다."""

    # 입력 검증
    if not request.messages and not request.conversation_text:
        raise HTTPException(
            status_code=400,
            detail="messages 또는 conversation_text 중 하나는 필수입니다.",
        )

    # 대화 텍스트 준비
    if request.conversation_text:
        conversation_text = request.conversation_text
    else:
        lines = []
        for msg in request.messages:
            role_name = {
                "user": "사용자",
                "assistant": "챗봇",
                "system": "시스템",
            }.get(msg.role, msg.role)
            lines.append(f"{role_name}: {msg.content}")
        conversation_text = "\n".join(lines)

    # 그래프 실행
    graph = get_graph()
    result = graph.invoke({
        "conversation_text": conversation_text,
        "messages": [],
    })

    # 결과 추출
    markdown = result.get("markdown", "")
    summary_json = result.get("summary", "{}")

    # topics, overall_summary, page_title 추출
    topics = []
    overall_summary = ""
    page_title = ""
    try:
        summary_data = json.loads(summary_json)
        topics = [s["topic"] for s in summary_data.get("summaries", [])]
        overall_summary = summary_data.get("overall_summary", "")
        page_title = summary_data.get("page_title", "")
        # page_title이 없으면 title 사용
        if not page_title:
            page_title = summary_data.get("title", "대화 요약")
    except json.JSONDecodeError:
        pass

    return DialogueSummaryResponse(
        markdown=markdown,
        topics=topics,
        overall_summary=overall_summary,
        page_title=page_title,
    )
