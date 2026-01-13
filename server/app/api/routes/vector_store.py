"""VectorStore API 라우트 - 벡터 DB 상태 확인 및 관리"""

from fastapi import APIRouter
from pydantic import BaseModel

from app.services.vector_store import VectorStore


router = APIRouter(prefix="/api/v1/vector-store", tags=["vector-store"])


class ResetResponse(BaseModel):
    """벡터 스토어 초기화 응답"""
    success: bool
    message: str = ""
    error: str | None = None


@router.post("/reset", response_model=ResetResponse)
async def reset_vector_store() -> ResetResponse:
    """벡터 DB 초기화 (모든 데이터 삭제)

    영상 및 노션 청크를 모두 삭제합니다.
    동기화 문제 해결 시 사용하세요.
    """
    try:
        store = VectorStore()
        old_stats = store.get_stats()
        store.reset()
        return ResetResponse(
            success=True,
            message=f"초기화 완료. 삭제된 데이터: 영상 {old_stats['video_chunks_count']}개, 노션 {old_stats['notion_chunks_count']}개 청크",
        )
    except Exception as e:
        return ResetResponse(
            success=False,
            error=str(e),
        )


class VectorStoreStatsResponse(BaseModel):
    """벡터 스토어 통계 응답"""
    success: bool
    video_chunks_count: int = 0
    notion_chunks_count: int = 0
    notion_pages: list[dict] = []
    error: str | None = None


@router.get("/stats", response_model=VectorStoreStatsResponse)
async def get_vector_store_stats() -> VectorStoreStatsResponse:
    """벡터 DB 상태 조회 (서버 프로세스 내부에서)

    서버가 보고 있는 벡터 DB의 실제 상태를 반환합니다.
    """
    try:
        store = VectorStore()
        stats = store.get_stats()

        # 노션 페이지 목록 가져오기
        notion_docs = store.get_all_notion_docs()

        return VectorStoreStatsResponse(
            success=True,
            video_chunks_count=stats["video_chunks_count"],
            notion_chunks_count=stats["notion_chunks_count"],
            notion_pages=notion_docs,
        )

    except Exception as e:
        return VectorStoreStatsResponse(
            success=False,
            error=str(e),
        )


class NotionChunkDetailResponse(BaseModel):
    """노션 청크 상세 응답"""
    success: bool
    total_chunks: int = 0
    pages: list[dict] = []
    error: str | None = None


@router.get("/notion-chunks", response_model=NotionChunkDetailResponse)
async def get_notion_chunks_detail() -> NotionChunkDetailResponse:
    """노션 청크 상세 정보 조회

    저장된 노션 청크들을 페이지별로 그룹화하여 반환합니다.
    """
    try:
        store = VectorStore()
        notion_collection = store.notion_collection

        all_notion = notion_collection.get(
            include=["documents", "metadatas"]
        )

        # 페이지별로 그룹화
        pages = {}
        for i, (doc_id, doc, metadata) in enumerate(zip(
            all_notion.get("ids", []),
            all_notion.get("documents", []),
            all_notion.get("metadatas", [])
        )):
            ndoc_id = metadata.get("ndoc_id", "unknown")
            title = metadata.get("ndoc_title", "제목 없음")

            if ndoc_id not in pages:
                pages[ndoc_id] = {
                    "ndoc_id": ndoc_id,
                    "title": title,
                    "url": metadata.get("url", ""),
                    "chunks": [],
                    "chunk_count": 0,
                }

            pages[ndoc_id]["chunks"].append({
                "id": doc_id,
                "content_preview": doc[:100] + "..." if len(doc) > 100 else doc,
                "content_length": len(doc),
            })
            pages[ndoc_id]["chunk_count"] += 1

        # chunks 상세는 제외하고 요약만 반환 (응답 크기 줄이기)
        pages_summary = []
        for page_data in pages.values():
            pages_summary.append({
                "ndoc_id": page_data["ndoc_id"],
                "title": page_data["title"],
                "url": page_data["url"],
                "chunk_count": page_data["chunk_count"],
            })

        return NotionChunkDetailResponse(
            success=True,
            total_chunks=len(all_notion.get("ids", [])),
            pages=pages_summary,
        )

    except Exception as e:
        return NotionChunkDetailResponse(
            success=False,
            error=str(e),
        )
