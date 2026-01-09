"""Notion API 스키마"""

from pydantic import BaseModel, Field


class ContentBlock(BaseModel):
    """블록 단위 콘텐츠 (출처 추적용)"""
    block_id: str = Field(..., description="블록 ID")
    section: str | None = Field(None, description="상위 헤딩 제목")
    type: str = Field(..., description="블록 타입 (heading_1, paragraph 등)")
    text: str = Field(..., description="블록 텍스트")
    depth: int = Field(..., description="들여쓰기 깊이")
    url: str = Field(..., description="블록 URL (페이지 URL + #block_id)")


class NotionAuthResponse(BaseModel):
    """OAuth 인증 응답"""
    auth_url: str = Field(..., description="Notion OAuth 인증 URL")


class NotionCallbackRequest(BaseModel):
    """OAuth 콜백 요청"""
    code: str = Field(..., description="Authorization code")


class NotionTokenResponse(BaseModel):
    """토큰 발급 응답"""
    access_token: str
    workspace_name: str
    workspace_id: str
    bot_id: str


class NotionPageInfo(BaseModel):
    """Notion 페이지 정보"""
    id: str = Field(..., description="페이지 ID")
    title: str = Field(..., description="페이지 제목")
    url: str = Field(..., description="페이지 URL")
    content: str = Field(..., description="페이지 본문 내용 (전체 텍스트, 벡터 DB용)")
    content_length: int = Field(..., description="본문 길이")
    content_blocks: list[ContentBlock] = Field(default_factory=list, description="구조화된 블록 정보 (출처 추적용)")


class NotionSearchRequest(BaseModel):
    """페이지 검색 요청"""
    access_token: str = Field(..., description="Notion access token")
    query: str = Field(default="", description="검색어 (빈 문자열이면 전체 검색)")
    page_size: int = Field(default=10, ge=1, le=100, description="검색 결과 수")


class NotionSearchResponse(BaseModel):
    """페이지 검색 응답"""
    success: bool
    pages: list[NotionPageInfo]
    total_count: int
    error: str | None = None


class NotionContentSearchRequest(BaseModel):
    """본문 내용 검색 요청"""
    access_token: str = Field(..., description="Notion access token")
    keyword: str = Field(..., min_length=1, description="검색할 키워드")
    page_size: int = Field(default=100, ge=1, le=100, description="검색 대상 페이지 수")


class NotionContentSearchResult(BaseModel):
    """본문 검색 결과"""
    id: str = Field(..., description="페이지 ID")
    title: str = Field(..., description="페이지 제목")
    url: str = Field(..., description="페이지 URL")
    snippet: str = Field(..., description="매칭된 부분 미리보기")
    content: str = Field(..., description="본문 전체 내용")
    content_length: int = Field(..., description="본문 길이")
    content_blocks: list[ContentBlock] = Field(default_factory=list, description="구조화된 블록 정보 (출처 추적용)")


class NotionContentSearchResponse(BaseModel):
    """본문 검색 응답"""
    success: bool
    results: list[NotionContentSearchResult]
    total_count: int
    error: str | None = None


class NotionPageContentRequest(BaseModel):
    """페이지 본문 가져오기 요청"""
    access_token: str = Field(..., description="Notion access token")
    page_ids: list[str] = Field(..., min_length=1, description="본문을 가져올 페이지 ID 목록")
