"""
Embedding Service - OpenAI 임베딩 생성
"""

import os
from typing import List
from openai import OpenAI
from tenacity import retry, wait_exponential, stop_after_attempt


class EmbeddingService:
    """
    OpenAI 텍스트 임베딩 서비스

    text-embedding-3-small 모델을 사용하여 텍스트를 벡터로 변환합니다.
    """

    def __init__(self, api_key: str | None = None):
        self.client = OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
        self.model = "text-embedding-3-small"
        self.dimensions = 1536  # text-embedding-3-small 기본 차원

    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=10),
        stop=stop_after_attempt(3)
    )
    def create_embedding(self, text: str) -> List[float]:
        """
        단일 텍스트의 임베딩 벡터 생성

        Args:
            text: 임베딩할 텍스트

        Returns:
            1536차원 임베딩 벡터
        """
        text = text.replace("\n", " ").strip()
        if not text:
            return [0.0] * self.dimensions

        response = self.client.embeddings.create(
            input=text,
            model=self.model
        )
        return response.data[0].embedding

    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=10),
        stop=stop_after_attempt(3)
    )
    def create_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        여러 텍스트의 임베딩 벡터 일괄 생성

        Args:
            texts: 임베딩할 텍스트 리스트

        Returns:
            임베딩 벡터 리스트
        """
        if not texts:
            return []

        # 빈 텍스트 처리
        processed_texts = [
            t.replace("\n", " ").strip() if t else " "
            for t in texts
        ]

        response = self.client.embeddings.create(
            input=processed_texts,
            model=self.model
        )

        # 인덱스 순서대로 정렬하여 반환
        sorted_embeddings = sorted(response.data, key=lambda x: x.index)
        return [item.embedding for item in sorted_embeddings]

    def combine_text_for_embedding(
        self,
        title: str,
        content: str,
        keywords: List[str] | None = None,
        max_length: int = 8000
    ) -> str:
        """
        제목, 내용, 키워드를 결합하여 임베딩용 텍스트 생성

        Args:
            title: 문서 제목
            content: 문서 본문
            keywords: 키워드 리스트
            max_length: 최대 문자 수

        Returns:
            결합된 텍스트
        """
        parts = [f"제목: {title}"]

        if keywords:
            parts.append(f"키워드: {', '.join(keywords)}")

        parts.append(f"내용: {content}")

        combined = "\n".join(parts)

        # 최대 길이 제한
        if len(combined) > max_length:
            combined = combined[:max_length]

        return combined
