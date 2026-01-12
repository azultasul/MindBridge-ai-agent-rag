"""Chat API 라우트."""

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.api.schemas.chat import ChatRequest, ChatResponse
from app.agents.chatbot import run_chatbot, stream_chatbot

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """채팅 메시지를 처리합니다.

    스트리밍이 비활성화된 경우 일반 JSON 응답을 반환합니다.
    스트리밍이 활성화된 경우 Server-Sent Events (SSE) 스트림을 반환합니다.
    """
    # 컨텍스트 준비
    video_context = None
    if request.video_context:
        video_context = {
            "video_id": request.video_context.video_id,
            "video_title": request.video_context.video_title,
            "video_channel": request.video_context.video_channel,
            "video_summary": request.video_context.video_summary,
            "transcript": request.video_context.transcript,
            "related_docs": request.video_context.related_docs,
        }

    # 대화 기록 변환
    chat_history = [
        {"role": msg.role, "content": msg.content}
        for msg in request.chat_history
    ]

    # 스트리밍 응답
    if request.stream:
        return StreamingResponse(
            stream_response(request.message, video_context, chat_history),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            },
        )

    # 일반 응답
    try:
        response_message = run_chatbot(
            message=request.message,
            video_context=video_context,
            chat_history=chat_history,
        )

        return ChatResponse(
            success=True,
            message=response_message,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


async def stream_response(
    message: str,
    video_context: dict | None,
    chat_history: list[dict],
):
    """SSE 스트림을 생성합니다."""
    try:
        async for chunk in stream_chatbot(
            message=message,
            video_context=video_context,
            chat_history=chat_history,
        ):
            # SSE 형식으로 전송
            data = json.dumps({"content": chunk}, ensure_ascii=False)
            yield f"data: {data}\n\n"

        # 스트림 종료 신호
        yield "data: [DONE]\n\n"

    except Exception as e:
        error_data = json.dumps({"error": str(e)}, ensure_ascii=False)
        yield f"data: {error_data}\n\n"
