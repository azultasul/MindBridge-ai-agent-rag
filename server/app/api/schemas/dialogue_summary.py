from typing import List, Optional

from pydantic import BaseModel, Field


class DialogueMessage(BaseModel):
    """대화 메시지"""
    role: str = Field(..., description="메시지 역할 (user, assistant, system)")
    content: str = Field(..., description="메시지 내용")


class DialogueSummaryRequest(BaseModel):
    """대화 요약 요청"""
    messages: Optional[List[DialogueMessage]] = Field(
        None, description="대화 메시지 목록"
    )
    conversation_text: Optional[str] = Field(
        None, description="대화 텍스트 (messages 대신 사용 가능)"
    )


class DialogueSummaryResponse(BaseModel):
    """대화 요약 응답"""
    markdown: str = Field(..., description="마크다운 형식의 요약")
    topics: List[str] = Field(default_factory=list, description="추출된 주제 목록")
    overall_summary: str = Field(default="", description="전체 요약")
    page_title: str = Field(default="", description="짧은 페이지 제목 (노션 저장용)")
