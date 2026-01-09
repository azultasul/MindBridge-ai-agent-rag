"""
Librarian Agent State Definition
"""

from typing import TypedDict, List, Optional, Annotated
from langchain_core.documents import Document
import operator


class VideoChunk(TypedDict):
    """영상 자막 청크"""
    start: float
    end: float
    text: str


class SummarySection(TypedDict):
    """요약 섹션"""
    timestamp: str
    title: str
    points: List[str]


class VideoSummary(TypedDict):
    """영상 요약 구조"""
    one_line_summary: str
    sections: List[SummarySection]


class VideoMetadata(TypedDict):
    """영상 메타데이터"""
    video_id: str
    title: str
    channel: str
    duration: int
    thumbnail_url: str
    published_at: str


class NotionDocument(TypedDict):
    """Notion 문서 정보"""
    id: str
    title: str
    url: str
    content: str
    tags: List[str]


class RecommendedDoc(TypedDict):
    """추천 문서 결과"""
    id: str
    title: str
    url: str
    score: float
    reason: str


class LibrarianState(TypedDict):
    """
    Librarian Agent의 공유 상태

    LangGraph StateGraph에서 노드 간 데이터를 전달하는 데 사용됩니다.
    """
    # 입력: Video Analyst 에이전트 출력 (전체 구조)
    metadata: VideoMetadata
    summary: VideoSummary
    keywords: List[str]
    transcript_chunks: List[VideoChunk]

    # Notion 인증 정보
    notion_access_token: str
    notion_database_id: Optional[str]

    # 중간 처리 결과
    video_embeddings_stored: bool  # 영상 벡터 저장 완료 여부
    notion_documents: List[NotionDocument]  # Notion에서 가져온 문서들
    notion_embeddings_stored: bool  # Notion 벡터 저장 완료 여부

    # 최종 출력: 추천 문서 Top 3
    recommended_documents: List[RecommendedDoc]

    # 에러 처리
    error: Optional[str]
