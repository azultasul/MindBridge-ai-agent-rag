"""
Reranking Service - Bi-Encoder + Cross-Encoder 리랭킹 파이프라인

2단계 리랭킹:
1. Bi-Encoder (all-MiniLM-L6-v2): 임베딩 생성 → 후보 추출
2. Cross-Encoder (ms-marco-MiniLM-L-6-v2): 정밀 리랭킹
"""

from typing import List, Dict, Any, Tuple
from sentence_transformers import SentenceTransformer, CrossEncoder


class RerankingService:
    """
    Bi-Encoder + Cross-Encoder 리랭킹 파이프라인

    1단계: Bi-Encoder로 임베딩 생성 (벡터 검색용)
    2단계: Cross-Encoder로 후보 리랭킹 (정밀도 향상)
    """

    BI_ENCODER_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    CROSS_ENCODER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    def __init__(self):
        """모델 초기화"""
        self.bi_encoder = SentenceTransformer(self.BI_ENCODER_MODEL)
        self.cross_encoder = CrossEncoder(self.CROSS_ENCODER_MODEL)

    # ============================================================
    # Bi-Encoder (임베딩 생성)
    # ============================================================

    def encode(self, text: str) -> List[float]:
        """
        단일 텍스트를 임베딩 벡터로 변환

        Args:
            text: 임베딩할 텍스트

        Returns:
            384차원 임베딩 벡터
        """
        embedding = self.bi_encoder.encode(text, convert_to_numpy=True)
        return embedding.tolist()

    def encode_batch(self, texts: List[str]) -> List[List[float]]:
        """
        여러 텍스트를 배치로 임베딩 벡터로 변환

        Args:
            texts: 임베딩할 텍스트 리스트

        Returns:
            384차원 임베딩 벡터 리스트
        """
        embeddings = self.bi_encoder.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()

    def get_embedding_dimension(self) -> int:
        """임베딩 차원 반환"""
        return self.bi_encoder.get_sentence_embedding_dimension()

    # ============================================================
    # Cross-Encoder (리랭킹)
    # ============================================================

    def rerank(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        문서 리스트를 질문과의 관련성 기준으로 리랭킹

        Args:
            query: 사용자 질문
            documents: 리랭킹할 문서 리스트
                       각 문서는 {"document": "텍스트", ...} 형식
            top_k: 반환할 상위 문서 수

        Returns:
            리랭킹된 상위 문서 리스트 (rerank_score 필드 추가)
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

    def score_pair(self, query: str, document: str) -> float:
        """
        단일 질문-문서 쌍의 관련성 점수 계산

        Args:
            query: 질문
            document: 문서 텍스트

        Returns:
            관련성 점수 (높을수록 관련성 높음)
        """
        score = self.cross_encoder.predict([(query, document)])
        return float(score[0])

    def score_pairs(self, pairs: List[Tuple[str, str]]) -> List[float]:
        """
        여러 질문-문서 쌍의 관련성 점수 일괄 계산

        Args:
            pairs: (질문, 문서) 튜플 리스트

        Returns:
            관련성 점수 리스트
        """
        scores = self.cross_encoder.predict(pairs)
        return [float(s) for s in scores]
