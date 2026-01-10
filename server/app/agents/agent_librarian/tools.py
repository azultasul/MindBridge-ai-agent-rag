"""
Agent Librarian Tools - 벡터 DB 서비스 레이어

제공 기능:
1. store_video_analysis - 영상 분석 결과 저장
2. store_notion_documents - 노션 문서 저장 (청크 분할)
3. recommend_related_docs - 관련 문서 Top 3 추천
4. search_for_chat - 채팅용 컨텍스트 검색
"""

from typing import List, Dict, Any
from collections import defaultdict

from .services.chroma_service import ChromaService
from .services.reranking_service import RerankingService


# ============================================================
# 싱글톤 서비스 인스턴스
# ============================================================

_chroma_service = None
_reranking_service = None


def get_chroma_service() -> ChromaService:
    """ChromaDB 서비스 싱글톤"""
    global _chroma_service
    if _chroma_service is None:
        _chroma_service = ChromaService()
    return _chroma_service


def get_reranking_service() -> RerankingService:
    """리랭킹 서비스 싱글톤 (Bi-Encoder + Cross-Encoder)"""
    global _reranking_service
    if _reranking_service is None:
        _reranking_service = RerankingService()
    return _reranking_service


# ============================================================
# [1] 영상 분석 결과 저장
# ============================================================

def store_video_analysis(video_analysis_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    영상 분석 API 응답을 벡터 DB에 저장

    Args:
        video_analysis_result: 영상 분석 API 응답
            {
                "success": true,
                "metadata": {"video_id": ..., "title": ...},
                "keywords": [...],
                "transcript_chunks": [{"start": ..., "end": ..., "text": ...}]
            }

    Returns:
        {"success": bool, "chunks_stored": int, "error": str | None}
    """
    try:
        if not video_analysis_result.get("success"):
            return {
                "success": False,
                "chunks_stored": 0,
                "error": "영상 분석 결과가 유효하지 않습니다"
            }

        metadata = video_analysis_result.get("metadata", {})
        keywords = video_analysis_result.get("keywords", [])
        transcript_chunks = video_analysis_result.get("transcript_chunks", [])

        video_id = metadata.get("video_id", "")
        video_title = metadata.get("title", "")

        if not video_id or not transcript_chunks:
            return {
                "success": False,
                "chunks_stored": 0,
                "error": "video_id 또는 transcript_chunks가 없습니다"
            }

        # 서비스 인스턴스
        chroma = get_chroma_service()
        reranking = get_reranking_service()

        # 청크 텍스트 추출 및 임베딩
        chunk_texts = [chunk.get("text", "") for chunk in transcript_chunks]
        embeddings = reranking.encode_batch(chunk_texts)

        # 벡터 DB에 저장
        stored_count = chroma.add_video_chunks(
            video_id=video_id,
            video_title=video_title,
            keywords=keywords,
            chunks=transcript_chunks,
            embeddings=embeddings
        )

        return {
            "success": True,
            "chunks_stored": stored_count,
            "error": None
        }

    except Exception as e:
        return {
            "success": False,
            "chunks_stored": 0,
            "error": str(e)
        }


# ============================================================
# [2] 노션 문서 저장 (청크 분할)
# ============================================================

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """
    텍스트를 청크로 분할

    Args:
        text: 분할할 텍스트
        chunk_size: 청크 크기 (문자 수)
        overlap: 오버랩 크기

    Returns:
        청크 리스트
    """
    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start = end - overlap

    return chunks


def store_notion_documents(notion_sync_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    노션 문서 연동 API 응답을 벡터 DB에 저장

    Args:
        notion_sync_result: 노션 연동 API 응답
            {
                "success": true,
                "results": [
                    {
                        "id": "...",
                        "title": "...",
                        "url": "...",
                        "content": "..."
                    }
                ],
                "total_count": 1
            }

    Returns:
        {"success": bool, "docs_stored": int, "chunks_stored": int, "error": str | None}
    """
    try:
        if not notion_sync_result.get("success"):
            return {
                "success": False,
                "docs_stored": 0,
                "chunks_stored": 0,
                "error": "노션 연동 결과가 유효하지 않습니다"
            }

        results = notion_sync_result.get("results", [])
        total_count = notion_sync_result.get("total_count", len(results))

        if not results:
            return {
                "success": True,
                "docs_stored": 0,
                "chunks_stored": 0,
                "error": None
            }

        # 서비스 인스턴스
        chroma = get_chroma_service()
        reranking = get_reranking_service()

        docs_stored = 0
        total_chunks_stored = 0

        for doc in results:
            ndoc_id = doc.get("id", "")
            ndoc_title = doc.get("title", "")
            url = doc.get("url", "")
            content = doc.get("content", "")

            if not ndoc_id or not content:
                continue

            # 청크 분할
            chunks = chunk_text(content)

            if not chunks:
                continue

            # 임베딩 생성
            embeddings = reranking.encode_batch(chunks)

            # 벡터 DB에 저장
            chunks_stored = chroma.add_notion_chunks(
                ndoc_id=ndoc_id,
                ndoc_title=ndoc_title,
                url=url,
                chunks=chunks,
                embeddings=embeddings,
                total_count=total_count
            )

            docs_stored += 1
            total_chunks_stored += chunks_stored

        return {
            "success": True,
            "docs_stored": docs_stored,
            "chunks_stored": total_chunks_stored,
            "error": None
        }

    except Exception as e:
        return {
            "success": False,
            "docs_stored": 0,
            "chunks_stored": 0,
            "error": str(e)
        }


# ============================================================
# [3] 관련 문서 추천 (2단계 방식)
# ============================================================

def recommend_related_docs(
    video_analysis_result: Dict[str, Any],
    top_k: int = 3
) -> Dict[str, Any]:
    """
    영상 기반으로 관련 노션 문서 Top 3 추천

    2단계 방식:
    1단계: 키워드 필터링으로 노션 문서 선별
    2단계: 영상 청크와 노션 청크 비교 후 점수 집계

    Args:
        video_analysis_result: 영상 분석 결과
        top_k: 반환할 문서 수

    Returns:
        {
            "success": bool,
            "recommendations": [
                {"ndoc_id": ..., "ndoc_title": ..., "url": ..., "score": ...}
            ],
            "error": str | None
        }
    """
    try:
        if not video_analysis_result.get("success"):
            return {
                "success": False,
                "recommendations": [],
                "error": "영상 분석 결과가 유효하지 않습니다"
            }

        keywords = video_analysis_result.get("keywords", [])
        transcript_chunks = video_analysis_result.get("transcript_chunks", [])

        if not transcript_chunks:
            return {
                "success": False,
                "recommendations": [],
                "error": "transcript_chunks가 없습니다"
            }

        # 서비스 인스턴스
        chroma = get_chroma_service()
        reranking = get_reranking_service()

        # 1단계: 키워드 기반 임베딩 생성
        keywords_text = " ".join(keywords)
        keywords_embedding = reranking.encode(keywords_text)

        # 키워드 필터링으로 노션 청크 검색 (10개)
        notion_results = chroma.search_notion_by_keyword_filter(
            query_embedding=keywords_embedding,
            keywords=keywords,
            top_k=10
        )

        if not notion_results:
            return {
                "success": True,
                "recommendations": [],
                "error": None
            }

        # 2단계: 영상 청크와 노션 청크 비교
        doc_scores = defaultdict(float)
        doc_info = {}

        for chunk in transcript_chunks:
            chunk_text = chunk.get("text", "")
            chunk_embedding = reranking.encode(chunk_text)

            # 노션 청크 검색
            results = chroma.search_notion_chunks(
                query_embedding=chunk_embedding,
                top_k=5
            )

            for result in results:
                ndoc_id = result.get("metadata", {}).get("ndoc_id", "")
                if ndoc_id:
                    doc_scores[ndoc_id] += result.get("score", 0)

                    if ndoc_id not in doc_info:
                        doc_info[ndoc_id] = {
                            "ndoc_id": ndoc_id,
                            "ndoc_title": result.get("metadata", {}).get("ndoc_title", ""),
                            "url": result.get("metadata", {}).get("url", "")
                        }

        # 점수 기준 정렬
        sorted_docs = sorted(
            doc_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )

        # Top K 반환
        recommendations = []
        for ndoc_id, score in sorted_docs[:top_k]:
            if ndoc_id in doc_info:
                rec = doc_info[ndoc_id].copy()
                rec["score"] = score
                recommendations.append(rec)

        return {
            "success": True,
            "recommendations": recommendations,
            "error": None
        }

    except Exception as e:
        return {
            "success": False,
            "recommendations": [],
            "error": str(e)
        }


# ============================================================
# [4] 채팅용 컨텍스트 검색 (Bi-Encoder + Cross-Encoder)
# ============================================================

def search_for_chat(
    query: str,
    video_id: str = None,
    top_k: int = 5
) -> List[Dict[str, Any]]:
    """
    채팅용 컨텍스트 검색 (Bi-Encoder + Cross-Encoder)

    LLM 호출 없이 검색 및 리랭킹만 수행합니다.
    chatbot 에이전트에서 이 결과를 컨텍스트로 활용합니다.

    Args:
        query: 사용자 질문
        video_id: 특정 영상 ID (선택)
        top_k: 반환할 결과 수

    Returns:
        리랭킹된 관련 청크 리스트
        [
            {
                "id": str,
                "document": str,
                "metadata": {...},
                "score": float,
                "rerank_score": float,
                "source_type": "video" | "notion"
            }
        ]
    """
    if not query:
        return []

    # 서비스 인스턴스
    chroma = get_chroma_service()
    reranking = get_reranking_service()

    # 1단계: Bi-Encoder로 후보 추출
    query_embedding = reranking.encode(query)

    # 영상 청크 검색
    video_results = chroma.search_video_chunks(
        query_embedding=query_embedding,
        top_k=10,
        video_id=video_id
    )

    # 노션 청크 검색
    notion_results = chroma.search_notion_chunks(
        query_embedding=query_embedding,
        top_k=10
    )

    # 결과 합치기 (최대 15개)
    all_candidates = []

    for result in video_results:
        result["source_type"] = "video"
        all_candidates.append(result)

    for result in notion_results:
        result["source_type"] = "notion"
        all_candidates.append(result)

    all_candidates = all_candidates[:15]

    if not all_candidates:
        return []

    # 2단계: Cross-Encoder로 리랭킹
    reranked = reranking.rerank(
        query=query,
        documents=all_candidates,
        top_k=top_k
    )

    return reranked


# ============================================================
# 유틸리티 함수
# ============================================================

def get_stats() -> Dict[str, int]:
    """벡터 DB 통계 조회"""
    chroma = get_chroma_service()
    return chroma.get_stats()


def reset_db():
    """벡터 DB 초기화"""
    chroma = get_chroma_service()
    chroma.reset()
