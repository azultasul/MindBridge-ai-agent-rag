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

    class Config:
        json_schema_extra = {
            "example": 
              {
                "messages": [
                    { "content": "파이썬에서 리스트와 튜플의 차이점이 뭐야?", "role": "user" },
                    { "content": "리스트는 변경 가능(mutable)하고, 튜플은 변경 불가능(immutable)합니다.", "role": "assistant" },
                    { "content": "언제 튜플을 쓰는 게 좋아?", "role": "user" },
                    { "content": "데이터가 변경되면 안 되는 경우나, 딕셔너리의 키로 사용할 때 튜플이 좋습니다.", "role": "assistant" },
                    { "content": "오늘 점심 뭐 먹을까?", "role": "user" },
                    { "content": "어떤 메뉴를 원하시나요? 일식, 중식, 한식 중에 선택해주세요.", "role": "assistant" },
                    { "content": "오늘은 일식이 좋겠어.", "role": "user" },
                    { "content": "그럼 근처 라멘집을 추천해 드릴게요.", "role": "assistant" }
                ]
              }
        }



class DialogueSummaryResponse(BaseModel):
    """대화 요약 응답"""
    markdown: str = Field(..., description="마크다운 형식의 요약")
    topics: List[str] = Field(default_factory=list, description="추출된 주제 목록")
    overall_summary: str = Field(default="", description="전체 요약")
