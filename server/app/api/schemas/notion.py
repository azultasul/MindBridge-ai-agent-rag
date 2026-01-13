"""Notion API 스키마"""

from typing import Literal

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


# =============================================================================
# 데이터베이스 및 페이지 생성 관련 스키마
# =============================================================================


class NotionDatabaseInfo(BaseModel):
    """Notion 데이터베이스 정보"""
    id: str = Field(..., description="데이터베이스 ID")
    title: str = Field(..., description="데이터베이스 제목")
    url: str = Field(..., description="데이터베이스 URL")


class NotionDatabaseListRequest(BaseModel):
    """데이터베이스 목록 요청"""
    access_token: str = Field(..., description="Notion access token")


class NotionDatabaseListResponse(BaseModel):
    """데이터베이스 목록 응답"""
    success: bool
    databases: list[NotionDatabaseInfo]
    total_count: int
    error: str | None = None


class NotionPropertyOption(BaseModel):
    """Notion 속성 옵션 (select, multi_select 등)"""
    name: str
    color: str = ""


class NotionPropertyInfo(BaseModel):
    """Notion 데이터베이스 속성 정보"""
    id: str = Field(..., description="속성 ID")
    name: str = Field(..., description="속성 이름")
    type: str = Field(..., description="속성 타입 (title, rich_text, select 등)")
    options: list[NotionPropertyOption] | None = Field(
        None, description="select, multi_select, status의 옵션 목록"
    )


class NotionSchemaRequest(BaseModel):
    """데이터베이스 스키마 요청"""
    access_token: str = Field(..., description="Notion access token")
    database_id: str = Field(..., description="데이터베이스 ID")


class NotionSchemaResponse(BaseModel):
    """데이터베이스 스키마 응답"""
    success: bool
    properties: list[NotionPropertyInfo]
    error: str | None = None


class NotionPropertyValue(BaseModel):
    """속성 값"""
    type: str = Field(..., description="속성 타입")
    value: str | int | float | bool | list[str] | None = Field(
        None, description="속성 값"
    )


class NotionCreatePageRequest(BaseModel):
    """페이지 생성 요청"""
    access_token: str = Field(..., description="Notion access token")
    database_id: str = Field(..., description="저장할 데이터베이스 ID")
    title: str = Field(..., description="페이지 제목")
    markdown_content: str = Field(..., description="마크다운 형식의 본문 내용")
    properties: dict[str, NotionPropertyValue] | None = Field(
        None, description="사용자 지정 속성 {속성이름: {type, value}}"
    )


class NotionCreatePageResponse(BaseModel):
    """페이지 생성 응답"""
    success: bool
    page_id: str | None = None
    page_url: str | None = None
    error: str | None = None


# =============================================================================
# 노션 페이지 동기화 관련 스키마
# =============================================================================


class NotionSyncPagesRequest(BaseModel):
    """노션 페이지 동기화 요청"""
    access_token: str = Field(..., description="Notion access token")
    page_ids: list[str] = Field(
        ..., min_length=1, max_length=50, description="동기화할 페이지 ID 목록 (최대 50개)"
    )


class NotionSyncAllPagesRequest(BaseModel):
    """모든 노션 페이지 동기화 요청"""
    access_token: str = Field(..., description="Notion access token")


class NotionSyncPagesResponse(BaseModel):
    """노션 페이지 동기화 응답"""
    success: bool
    task_id: str | None = Field(None, description="작업 ID (성공 시)")
    error: str | None = Field(None, description="에러 메시지 (실패 시)")


class NotionSyncStatusResponse(BaseModel):
    """노션 페이지 동기화 상태 응답"""
    success: bool
    status: Literal["pending", "processing", "completed", "failed"] | None = Field(
        None, description="작업 상태"
    )
    progress: int | None = Field(None, description="완료된 페이지 수")
    total: int | None = Field(None, description="전체 페이지 수")
    error: str | None = Field(None, description="에러 메시지 (실패 시)")
