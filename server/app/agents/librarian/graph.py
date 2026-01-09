"""
Librarian Agent - LangGraph StateGraph 정의

워크플로우:
1. 영상 콘텐츠를 벡터 DB에 저장
2. 키워드로 Notion 문서 검색 (10개)
3. Notion 문서를 벡터 DB에 저장
4. 영상-Notion 유사도 기반 벡터 검색
5. LLM 리랭킹으로 Top 3 추천
"""

from functools import lru_cache
from typing import Dict, Any

from langgraph.graph import StateGraph, END

from app.agents.librarian.state import LibrarianState
from app.agents.librarian.services.embedding import EmbeddingService
from app.agents.librarian.services.chroma_service import ChromaService
from app.agents.librarian.services.notion_service import NotionService
from app.agents.librarian.tools import (
    store_video_to_vectordb,
    fetch_notion_documents,
    store_notion_to_vectordb,
    search_similar_notion_docs,
    rerank_documents,
)


# 서비스 인스턴스 (싱글톤)
_embedding_service = None
_chroma_service = None


def get_embedding_service() -> EmbeddingService:
    """임베딩 서비스 싱글톤"""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service


def get_chroma_service() -> ChromaService:
    """ChromaDB 서비스 싱글톤"""
    global _chroma_service
    if _chroma_service is None:
        _chroma_service = ChromaService()
    return _chroma_service


# ============================================================
# LangGraph 노드 함수들
# ============================================================

def store_video_node(state: LibrarianState) -> Dict[str, Any]:
    """
    노드 1: 영상 콘텐츠를 벡터 DB에 저장

    Video Analyst가 생성한 요약과 자막 청크를 ChromaDB에 저장합니다.
    """
    try:
        embedding_service = get_embedding_service()
        chroma_service = get_chroma_service()

        success = store_video_to_vectordb(
            metadata=state["metadata"],
            summary=state["summary"],
            keywords=state["keywords"],
            transcript_chunks=state.get("transcript_chunks", []),
            chroma_service=chroma_service,
            embedding_service=embedding_service
        )

        return {"video_embeddings_stored": success}

    except Exception as e:
        return {
            "video_embeddings_stored": False,
            "error": f"영상 벡터 저장 실패: {str(e)}"
        }


def fetch_notion_node(state: LibrarianState) -> Dict[str, Any]:
    """
    노드 2: Notion에서 키워드 기반 문서 검색

    Video Analyst가 추출한 키워드를 사용하여 Notion API로 관련 문서 10개를 가져옵니다.
    """
    try:
        documents = fetch_notion_documents(
            keywords=state["keywords"],
            notion_access_token=state["notion_access_token"],
            database_id=state.get("notion_database_id"),
            max_results=10
        )

        # NotionDocument 형식으로 변환
        notion_docs = [
            {
                "id": doc["id"],
                "title": doc["title"],
                "url": doc["url"],
                "content": doc.get("content", ""),
                "tags": doc.get("tags", [])
            }
            for doc in documents
        ]

        return {"notion_documents": notion_docs}

    except Exception as e:
        return {
            "notion_documents": [],
            "error": f"Notion 문서 검색 실패: {str(e)}"
        }


def store_notion_node(state: LibrarianState) -> Dict[str, Any]:
    """
    노드 3: Notion 문서를 벡터 DB에 저장

    검색된 Notion 문서들을 임베딩하여 ChromaDB에 저장합니다.
    """
    try:
        documents = state.get("notion_documents", [])

        if not documents:
            return {"notion_embeddings_stored": True}

        embedding_service = get_embedding_service()
        chroma_service = get_chroma_service()

        # 사용자 ID 생성 (Notion workspace 기반)
        notion_service = NotionService(access_token=state["notion_access_token"])
        user_id = notion_service.user_id

        count = store_notion_to_vectordb(
            documents=documents,
            user_id=user_id,
            chroma_service=chroma_service,
            embedding_service=embedding_service
        )

        return {"notion_embeddings_stored": count > 0}

    except Exception as e:
        return {
            "notion_embeddings_stored": False,
            "error": f"Notion 벡터 저장 실패: {str(e)}"
        }


def search_and_rerank_node(state: LibrarianState) -> Dict[str, Any]:
    """
    노드 4: 벡터 검색 및 LLM 리랭킹

    1. 영상 요약 기반으로 Notion 벡터 검색
    2. LLM을 사용하여 유사도 + 관련성 기반 리랭킹
    3. Top 3 문서 추천
    """
    try:
        embedding_service = get_embedding_service()
        chroma_service = get_chroma_service()

        # 사용자 ID
        notion_service = NotionService(access_token=state["notion_access_token"])
        user_id = notion_service.user_id

        # 벡터 검색
        similar_docs = search_similar_notion_docs(
            summary=state["summary"],
            keywords=state["keywords"],
            user_id=user_id,
            chroma_service=chroma_service,
            embedding_service=embedding_service,
            top_k=10
        )

        if not similar_docs:
            return {"recommended_documents": []}

        # LLM 리랭킹
        video_title = state["metadata"].get("title", "")
        reranked = rerank_documents(
            video_title=video_title,
            summary=state["summary"],
            keywords=state["keywords"],
            documents=similar_docs,
            top_k=3
        )

        # RecommendedDoc 형식으로 변환
        recommended = [
            {
                "id": doc["id"],
                "title": doc["title"],
                "url": doc["url"],
                "score": doc["score"],
                "reason": doc["reason"]
            }
            for doc in reranked
        ]

        return {"recommended_documents": recommended}

    except Exception as e:
        return {
            "recommended_documents": [],
            "error": f"검색 및 리랭킹 실패: {str(e)}"
        }


# ============================================================
# 조건부 라우팅 함수
# ============================================================

def should_continue_after_video(state: LibrarianState) -> str:
    """영상 저장 후 계속 진행할지 결정"""
    if state.get("error"):
        return "end"
    return "fetch_notion"


def should_continue_after_notion(state: LibrarianState) -> str:
    """Notion 검색 후 계속 진행할지 결정"""
    if not state.get("notion_documents"):
        return "end"  # 검색된 문서가 없으면 종료
    return "store_notion"


# ============================================================
# 그래프 빌더
# ============================================================

@lru_cache(maxsize=1)
def build_librarian_graph() -> StateGraph:
    """
    Librarian Agent 그래프 빌드

    흐름:
    START → store_video → fetch_notion → store_notion → search_rerank → END
    """
    workflow = StateGraph(LibrarianState)

    # 노드 추가
    workflow.add_node("store_video", store_video_node)
    workflow.add_node("fetch_notion", fetch_notion_node)
    workflow.add_node("store_notion", store_notion_node)
    workflow.add_node("search_rerank", search_and_rerank_node)

    # 엣지 설정
    workflow.set_entry_point("store_video")

    workflow.add_conditional_edges(
        "store_video",
        should_continue_after_video,
        {
            "fetch_notion": "fetch_notion",
            "end": END
        }
    )

    workflow.add_conditional_edges(
        "fetch_notion",
        should_continue_after_notion,
        {
            "store_notion": "store_notion",
            "end": END
        }
    )

    workflow.add_edge("store_notion", "search_rerank")
    workflow.add_edge("search_rerank", END)

    return workflow.compile()


# ============================================================
# 실행 함수
# ============================================================

def run_librarian(
    video_analysis_result: Dict[str, Any],
    notion_access_token: str,
    notion_database_id: str | None = None
) -> Dict[str, Any]:
    """
    Librarian Agent 실행

    Args:
        video_analysis_result: Video Analyst 에이전트의 전체 출력
            {
                "success": bool,
                "error": str | None,
                "metadata": {"video_id": ..., "title": ..., ...},
                "summary": {"one_line_summary": ..., "sections": [...]},
                "keywords": [...],
                "transcript_chunks": [...]
            }
        notion_access_token: Notion OAuth 액세스 토큰
        notion_database_id: 특정 Notion DB ID (선택)

    Returns:
        {
            "video_stored": bool,
            "notion_synced": bool,
            "recommended_documents": [
                {"id": ..., "title": ..., "url": ..., "score": ..., "reason": ...}
            ],
            "error": str | None
        }
    """
    # Video Analysis 결과 검증
    if not video_analysis_result.get("success", False):
        return {
            "video_stored": False,
            "notion_synced": False,
            "recommended_documents": [],
            "error": video_analysis_result.get("error", "Video analysis failed")
        }

    graph = build_librarian_graph()

    # 초기 상태 설정 (Video Analysis 출력 구조 그대로 사용)
    initial_state: LibrarianState = {
        "metadata": video_analysis_result.get("metadata", {}),
        "summary": video_analysis_result.get("summary", {}),
        "keywords": video_analysis_result.get("keywords", []),
        "transcript_chunks": video_analysis_result.get("transcript_chunks", []),
        "notion_access_token": notion_access_token,
        "notion_database_id": notion_database_id,
        "video_embeddings_stored": False,
        "notion_documents": [],
        "notion_embeddings_stored": False,
        "recommended_documents": [],
        "error": None
    }

    # 그래프 실행
    final_state = graph.invoke(initial_state)

    return {
        "video_stored": final_state.get("video_embeddings_stored", False),
        "notion_synced": final_state.get("notion_embeddings_stored", False),
        "recommended_documents": final_state.get("recommended_documents", []),
        "error": final_state.get("error")
    }
