"""
RAG - Bi-Encoder + Cross-Encoder 검색 파이프라인

2단계 검색:
1. Bi-Encoder: 벡터 유사도 기반 후보 검색 (VectorStore 활용)
2. Cross-Encoder: 후보 문서 정밀 리랭킹

모델:
- Cross-Encoder: cross-encoder/ms-marco-MiniLM-L-6-v2
"""

from typing import List, Dict, Any, Optional
from sentence_transformers import CrossEncoder

from .vector_store import VectorStore


class RAG:
    """
    RAG 검색 파이프라인

    Bi-Encoder로 후보를 빠르게 검색하고,
    Cross-Encoder로 정밀 리랭킹하여 최종 결과를 반환합니다.
    """

    CROSS_ENCODER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    def __init__(self, vector_store: VectorStore):
        """
        Args:
            vector_store: 벡터 저장소 인스턴스
        """
        self.vector_store = vector_store
        self._cross_encoder = None

    @property
    def cross_encoder(self):
        """Cross-Encoder 모델 (지연 초기화)"""
        if self._cross_encoder is None:
            self._cross_encoder = CrossEncoder(self.CROSS_ENCODER_MODEL)
        return self._cross_encoder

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
        RAG 검색 수행 (Bi-Encoder → Cross-Encoder)

        Args:
            query: 검색 쿼리
            video_id: 특정 영상으로 필터 (선택)
            top_k: 최종 반환할 결과 수
            bi_encoder_top_k: Bi-Encoder 단계에서 가져올 후보 수

        Returns:
            리랭킹된 검색 결과 리스트
            [{"id", "document", "metadata", "score", "rerank_score", "source_type"}]
        """
        if not query:
            return []

        # 1단계: Bi-Encoder 검색
        candidates = self._bi_encoder_search(
            query=query,
            video_id=video_id,
            top_k=bi_encoder_top_k
        )

        if not candidates:
            return []

        # 2단계: Cross-Encoder 리랭킹
        reranked = self._cross_encoder_rerank(
            query=query,
            documents=candidates,
            top_k=top_k
        )

        return reranked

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

    # ============================================================
    # 2단계: Cross-Encoder 리랭킹
    # ============================================================

    def _cross_encoder_rerank(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Cross-Encoder 기반 리랭킹

        (쿼리, 문서) 쌍을 직접 비교하여 정밀한 관련성 점수를 계산합니다.

        Args:
            query: 검색 쿼리
            documents: 리랭킹할 문서 리스트
            top_k: 반환할 상위 문서 수

        Returns:
            리랭킹된 문서 리스트 (rerank_score 필드 추가)
        """
        if not documents:
            return []

        # 질문-문서 쌍 생성
        pairs = [
            (query, doc.get("document", ""))
            for doc in documents
        ]

        # Cross-Encoder 점수 계산
        scores = self.cross_encoder.predict(pairs)

        # 점수와 함께 정렬
        scored_docs = []
        for i, doc in enumerate(documents):
            doc_with_score = doc.copy()
            doc_with_score["rerank_score"] = float(scores[i])
            scored_docs.append(doc_with_score)

        # 점수 기준 내림차순 정렬
        scored_docs.sort(key=lambda x: x["rerank_score"], reverse=True)

        return scored_docs[:top_k]
