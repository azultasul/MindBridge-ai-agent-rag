"""
Librarian Agent API Schemas (Pydantic Models)
"""

from pydantic import BaseModel, Field
from typing import List, Optional


class VideoChunkSchema(BaseModel):
    """영상 자막 청크 스키마"""
    start: float = Field(..., description="시작 시간 (초)")
    end: float = Field(..., description="종료 시간 (초)")
    text: str = Field(..., description="자막 텍스트")


class SummarySectionSchema(BaseModel):
    """요약 섹션 스키마"""
    timestamp: str = Field(..., description="타임스탬프 (00:00 형식)")
    title: str = Field(..., description="섹션 제목")
    points: List[str] = Field(..., description="핵심 포인트 리스트")


class VideoSummarySchema(BaseModel):
    """영상 요약 스키마"""
    one_line_summary: str = Field(..., description="한 줄 요약")
    sections: List[SummarySectionSchema] = Field(..., description="섹션별 요약")


class VideoMetadataSchema(BaseModel):
    """영상 메타데이터 스키마"""
    video_id: str = Field(..., description="YouTube 비디오 ID")
    title: str = Field(..., description="영상 제목")
    channel: str = Field(..., description="채널명")
    duration: int = Field(..., description="영상 길이 (초)")
    thumbnail_url: str = Field(..., description="썸네일 URL")
    published_at: str = Field(..., description="게시일 (YYYYMMDD)")


class VideoAnalysisResult(BaseModel):
    """Video Analyst 에이전트 전체 출력 스키마"""
    success: bool = Field(..., description="분석 성공 여부")
    error: Optional[str] = Field(None, description="에러 메시지")
    metadata: VideoMetadataSchema = Field(..., description="영상 메타데이터")
    summary: VideoSummarySchema = Field(..., description="영상 요약")
    keywords: List[str] = Field(..., description="추출된 키워드 (3개)")
    transcript_chunks: List[VideoChunkSchema] = Field(
        default_factory=list,
        description="자막 청크 리스트"
    )


class SearchRequest(BaseModel):
    """검색 요청 스키마"""
    video_analysis: VideoAnalysisResult = Field(..., description="Video Analyst 에이전트 출력")
    notion_access_token: str = Field(..., description="Notion OAuth 액세스 토큰")
    notion_database_id: Optional[str] = Field(
        None,
        description="특정 Notion DB ID (없으면 전체 검색)"
    )


class RecommendedDocument(BaseModel):
    """추천 문서 스키마"""
    id: str = Field(..., description="Notion 페이지 ID")
    title: str = Field(..., description="문서 제목")
    url: str = Field(..., description="Notion 페이지 URL")
    score: float = Field(..., ge=0, le=1, description="유사도 점수 (0-1)")
    reason: str = Field(..., description="추천 이유")


class SearchResponse(BaseModel):
    """검색 응답 스키마"""
    video_id: str = Field(..., description="처리된 영상 ID")
    documents: List[RecommendedDocument] = Field(
        ...,
        description="추천 문서 리스트 (Top 3)"
    )
    video_stored: bool = Field(..., description="영상 벡터 저장 여부")
    notion_synced: bool = Field(..., description="Notion 벡터 동기화 여부")


class SyncNotionRequest(BaseModel):
    """Notion 동기화 요청 스키마"""
    notion_access_token: str = Field(..., description="Notion OAuth 액세스 토큰")
    database_id: Optional[str] = Field(None, description="동기화할 DB ID")


class SyncNotionResponse(BaseModel):
    """Notion 동기화 응답 스키마"""
    status: str = Field(..., description="상태 (queued, processing, completed, failed)")
    message: str = Field(..., description="상태 메시지")
    synced_count: int = Field(default=0, description="동기화된 문서 수")
