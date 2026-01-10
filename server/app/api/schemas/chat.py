"""Chat API 스키마."""

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """채팅 메시지."""

    role: str = Field(..., description="메시지 역할", pattern="^(user|assistant)$")
    content: str = Field(..., description="메시지 내용")


class VideoContext(BaseModel):
    """영상 컨텍스트."""

    video_id: str = Field(default="", description="YouTube 영상 ID")
    video_title: str = Field(default="", description="영상 제목")
    video_channel: str = Field(default="", description="채널명")
    video_summary: str = Field(default="", description="영상 요약")
    transcript: str = Field(default="", description="자막 텍스트")
    related_docs: list[dict] = Field(default_factory=list, description="관련 Notion 문서")


class ChatRequest(BaseModel):
    """채팅 요청 스키마."""

    message: str = Field(..., description="사용자 메시지", min_length=1)
    video_context: VideoContext | None = Field(default=None, description="영상 컨텍스트")
    chat_history: list[ChatMessage] = Field(default_factory=list, description="이전 대화 기록")
    stream: bool = Field(default=False, description="스트리밍 응답 여부")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "message": "이 영상의 핵심 내용이 뭐야?",
                    "video_context": {
                        "video_title": "AI 강의",
                        "video_channel": "테크 채널",
                        "video_summary": "이 영상은 AI의 기초에 대해 설명합니다.",
                        "transcript": "[00:00] 안녕하세요. 오늘은 AI에 대해 알아보겠습니다...",
                    },
                    "chat_history": [],
                    "stream": False,
                }
            ]
        }
    }


class ChatResponse(BaseModel):
    """채팅 응답 스키마 (비스트리밍)."""

    success: bool
    message: str = Field(..., description="AI 응답 메시지")
    error: str | None = None

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "success": True,
                    "message": "이 영상의 핵심 내용은 AI의 기초 개념입니다...",
                }
            ]
        }
    }
