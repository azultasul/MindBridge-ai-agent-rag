"""YouTube 자막 벡터 DB 관리 서비스.

Chroma를 사용하여 YouTube 자막을 벡터화하고 의미론적 검색을 수행합니다.
"""

from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

from app.core.config import settings


class TranscriptVectorStore:
    """YouTube 자막 벡터 DB 관리 (싱글톤 패턴)."""

    _instance = None

    def __new__(cls):
        """싱글톤 인스턴스 생성."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """벡터 스토어 초기화."""
        if self._initialized:
            return

        # OpenAI 임베딩 모델 (text-embedding-3-small)
        self.embeddings = OpenAIEmbeddings(
            model="text-embedding-3-small",
            api_key=settings.OPENAI_API_KEY,
        )

        # Chroma 벡터 스토어
        self.chroma = Chroma(
            collection_name="youtube_transcripts",
            embedding_function=self.embeddings,
            persist_directory="./chroma_db",  # 로컬 영속성
        )

        self._initialized = True

    def add_video_transcript(
        self,
        video_id: str,
        segments: list,
        metadata: dict,
    ) -> int:
        """자막을 벡터화하여 저장합니다.

        Args:
            video_id: YouTube 영상 ID
            segments: 자막 청크 리스트 (chunk_for_vector_db 결과)
            metadata: 영상 메타데이터 (title, channel 등)

        Returns:
            저장된 청크 개수
        """
        from app.services.youtube import chunk_for_vector_db

        # 기존 데이터 삭제 (중복 방지)
        self.delete_video(video_id)

        # 자막 청킹
        chunks = chunk_for_vector_db(segments, video_id, metadata)

        if not chunks:
            return 0

        # 벡터화 및 저장
        texts = [c["text"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]
        ids = [c["metadata"]["segment_id"] for c in chunks]

        self.chroma.add_texts(
            texts=texts,
            metadatas=metadatas,
            ids=ids,
        )

        return len(chunks)

    def search_by_query(
        self,
        query: str,
        video_id: str | None = None,
        top_k: int = 5,
    ) -> list[dict]:
        """사용자 질문과 관련된 자막 세그먼트를 검색합니다.

        Args:
            query: 사용자 질문
            video_id: 특정 영상으로 필터링 (None이면 전체 검색)
            top_k: 반환할 결과 개수

        Returns:
            검색 결과 리스트 (텍스트, 타임스탬프, 링크 포함)
        """
        # 필터 설정
        filter_dict = {"video_id": video_id} if video_id else None

        # 의미론적 검색 (유사도 점수 포함)
        results = self.chroma.similarity_search_with_score(
            query=query,
            k=top_k,
            filter=filter_dict,
        )

        # 결과 포맷팅
        formatted_results = []
        for doc, score in results:
            formatted_results.append({
                "text": doc.page_content,
                "score": float(score),
                "timestamp": doc.metadata.get("formatted_timestamp", "00:00"),
                "timestamp_link": doc.metadata.get("timestamp_link", ""),
                "start": doc.metadata.get("start", 0.0),
                "video_title": doc.metadata.get("video_title", ""),
                "video_channel": doc.metadata.get("video_channel", ""),
            })

        return formatted_results

    def delete_video(self, video_id: str):
        """특정 영상의 모든 벡터 데이터를 삭제합니다.

        Args:
            video_id: YouTube 영상 ID
        """
        try:
            self.chroma.delete(where={"video_id": video_id})
        except Exception:
            # 데이터가 없어도 무시
            pass

    def clear_all(self):
        """모든 벡터 데이터를 삭제합니다 (테스트용)."""
        try:
            # Collection 전체 삭제
            self.chroma._client.delete_collection("youtube_transcripts")
            # 재생성
            self.chroma = Chroma(
                collection_name="youtube_transcripts",
                embedding_function=self.embeddings,
                persist_directory="./chroma_db",
            )
        except Exception:
            pass
