"""
RAG - Bi-Encoder 검색 파이프라인

Bi-Encoder(OpenAI 임베딩)를 사용한 벡터 유사도 기반 검색
"""

from typing import List, Dict, Any, Optional

from .vector_store import VectorStore


class RAG:
    """
    RAG 검색 파이프라인

    Bi-Encoder로 후보를 검색하여 결과를 반환합니다.
    """

    def __init__(self, vector_store: VectorStore):
        """
        Args:
            vector_store: 벡터 저장소 인스턴스
        """
        self.vector_store = vector_store

    # ============================================================
    # 통합 검색
    # ============================================================

    def retrieve(
        self,
        query: str,
        video_id: Optional[str] = None,
        top_k: int = 5,
        bi_encoder_top_k: int = 15
    ) -> List[Dict[str, Any]]:
        """
        RAG 검색 수행 (Bi-Encoder)

        Args:
            query: 검색 쿼리
            video_id: 특정 영상으로 필터 (선택)
            top_k: 최종 반환할 결과 수
            bi_encoder_top_k: Bi-Encoder 단계에서 가져올 후보 수 (미사용, 호환성 유지)

        Returns:
            검색 결과 리스트
            [{"id", "document", "metadata", "score", "source_type"}]
        """
        if not query:
            return []

        # Bi-Encoder 검색
        results = self._bi_encoder_search(
            query=query,
            video_id=video_id,
            top_k=top_k
        )

        return results

    # ============================================================
    # 1단계: Bi-Encoder 검색
    # ============================================================

    def _bi_encoder_search(
        self,
        query: str,
        video_id: Optional[str] = None,
        top_k: int = 15
    ) -> List[Dict[str, Any]]:
        """
        Bi-Encoder 기반 벡터 검색

        VectorStore를 통해 영상/노션 청크에서 유사한 문서를 검색합니다.

        Args:
            query: 검색 쿼리
            video_id: 특정 영상으로 필터 (선택)
            top_k: 반환할 후보 수

        Returns:
            후보 문서 리스트 (source_type 포함)
        """
        # 영상 청크 검색
        video_results = self.vector_store.search_video_chunks(
            query=query,
            top_k=top_k // 2 + 5,
            video_id=video_id
        )
        for result in video_results:
            result["source_type"] = "video"

        # 노션 청크 검색
        notion_results = self.vector_store.search_notion_chunks(
            query=query,
            top_k=top_k // 2 + 5
        )
        for result in notion_results:
            result["source_type"] = "notion"

        # 결과 합치기
        all_candidates = video_results + notion_results

        # 점수 기준 정렬 후 상위 top_k 반환
        all_candidates.sort(key=lambda x: x.get("score", 0), reverse=True)

        return all_candidates[:top_k]
