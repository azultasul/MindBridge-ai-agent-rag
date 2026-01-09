"""
Chroma Service - 벡터 데이터베이스 관리
"""

import os
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings


class ChromaService:
    """
    ChromaDB 벡터 데이터베이스 서비스

    영상 콘텐츠와 Notion 문서를 벡터화하여 저장하고 검색합니다.
    """

    # 컬렉션 이름 상수
    COLLECTION_VIDEO = "video_content"
    COLLECTION_NOTION = "notion_documents"

    def __init__(
        self,
        persist_directory: str | None = None
    ):
        """
        ChromaDB 서비스 초기화

        Args:
            persist_directory: 데이터 저장 경로 (None이면 메모리 모드)
        """
        self.persist_directory = persist_directory or os.getenv(
            "CHROMA_PERSIST_DIR",
            "./chroma_data"
        )

        # 영구 저장 클라이언트 생성
        self.client = chromadb.PersistentClient(
            path=self.persist_directory,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )

        self._video_collection = None
        self._notion_collection = None

    @property
    def video_collection(self):
        """영상 콘텐츠 컬렉션 (지연 초기화)"""
        if self._video_collection is None:
            self._video_collection = self.client.get_or_create_collection(
                name=self.COLLECTION_VIDEO,
                metadata={"hnsw:space": "cosine"}
            )
        return self._video_collection

    @property
    def notion_collection(self):
        """Notion 문서 컬렉션 (지연 초기화)"""
        if self._notion_collection is None:
            self._notion_collection = self.client.get_or_create_collection(
                name=self.COLLECTION_NOTION,
                metadata={"hnsw:space": "cosine"}
            )
        return self._notion_collection

    def upsert_video_chunks(
        self,
        video_id: str,
        chunks: List[Dict[str, Any]],
        embeddings: List[List[float]]
    ) -> int:
        """
        영상 자막 청크를 벡터 DB에 저장

        Args:
            video_id: YouTube 비디오 ID
            chunks: 자막 청크 리스트 [{"start": 0.0, "end": 5.0, "text": "..."}]
            embeddings: 각 청크의 임베딩 벡터

        Returns:
            저장된 벡터 수
        """
        ids = []
        documents = []
        metadatas = []

        for i, chunk in enumerate(chunks):
            vector_id = f"{video_id}_chunk_{i}"
            ids.append(vector_id)
            documents.append(chunk.get("text", ""))
            metadatas.append({
                "video_id": video_id,
                "chunk_index": i,
                "start": chunk.get("start", 0),
                "end": chunk.get("end", 0),
                "type": "video_chunk"
            })

        self.video_collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )

        return len(ids)

    def upsert_video_keywords(
        self,
        video_id: str,
        title: str,
        keywords: List[str],
        embedding: List[float]
    ) -> bool:
        """
        영상 키워드를 벡터 DB에 저장

        Args:
            video_id: YouTube 비디오 ID
            title: 영상 제목
            keywords: 키워드 리스트
            embedding: 키워드의 임베딩 벡터

        Returns:
            성공 여부
        """
        vector_id = f"{video_id}_keywords"
        keywords_text = ", ".join(keywords)

        self.video_collection.upsert(
            ids=[vector_id],
            embeddings=[embedding],
            documents=[f"제목: {title}\n키워드: {keywords_text}"],
            metadatas=[{
                "video_id": video_id,
                "title": title,
                "keywords": keywords_text,  # Chroma는 리스트 미지원
                "type": "video_keywords"
            }]
        )

        return True

    def upsert_notion_documents(
        self,
        documents: List[Dict[str, Any]],
        embeddings: List[List[float]],
        user_id: str
    ) -> int:
        """
        Notion 문서들을 벡터 DB에 저장

        Args:
            documents: Notion 문서 리스트
            embeddings: 각 문서의 임베딩 벡터
            user_id: 사용자 식별자 (Notion workspace ID 등)

        Returns:
            저장된 벡터 수
        """
        ids = []
        docs = []
        metadatas = []

        for doc in documents:
            vector_id = f"notion_{user_id}_{doc['id']}"
            ids.append(vector_id)
            docs.append(doc.get("content", ""))
            metadatas.append({
                "notion_page_id": doc["id"],
                "title": doc.get("title", "")[:500],
                "url": doc.get("url", ""),
                "tags": ",".join(doc.get("tags", [])),  # Chroma는 리스트 미지원
                "user_id": user_id,
                "type": "notion_document"
            })

        self.notion_collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=docs,
            metadatas=metadatas
        )

        return len(ids)

    def search_similar_video(
        self,
        query_embedding: List[float],
        top_k: int = 10,
        video_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        영상 컬렉션에서 유사한 벡터 검색

        Args:
            query_embedding: 쿼리 임베딩 벡터
            top_k: 반환할 결과 수
            video_id: 특정 영상으로 필터 (선택)

        Returns:
            검색 결과 리스트
        """
        where_filter = None
        if video_id:
            where_filter = {"video_id": video_id}

        results = self.video_collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )

        return self._format_search_results(results)

    def search_similar_notion(
        self,
        query_embedding: List[float],
        user_id: str,
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Notion 컬렉션에서 유사한 벡터 검색

        Args:
            query_embedding: 쿼리 임베딩 벡터
            user_id: 사용자 식별자
            top_k: 반환할 결과 수

        Returns:
            검색 결과 리스트
        """
        results = self.notion_collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where={"user_id": user_id},
            include=["documents", "metadatas", "distances"]
        )

        return self._format_search_results(results)

    def search_notion_by_keywords(
        self,
        query_embedding: List[float],
        user_id: str,
        keywords: List[str],
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        키워드 기반으로 관련 Notion 문서 검색

        벡터 유사도 검색을 수행하고 결과를 반환합니다.
        키워드는 메타데이터에 포함되어 있으므로, 검색 후 필터링 가능합니다.

        Args:
            query_embedding: 쿼리 임베딩 벡터
            user_id: 사용자 식별자
            keywords: 키워드 리스트 (참고용)
            top_k: 반환할 결과 수

        Returns:
            관련 Notion 문서 리스트
        """
        return self.search_similar_notion(
            query_embedding=query_embedding,
            user_id=user_id,
            top_k=top_k
        )

    def _format_search_results(
        self,
        results: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        ChromaDB 검색 결과를 통일된 형식으로 변환

        Args:
            results: ChromaDB query 결과

        Returns:
            [{"id": ..., "score": ..., "document": ..., "metadata": {...}}]
        """
        formatted = []

        if not results or not results.get("ids") or not results["ids"][0]:
            return formatted

        ids = results["ids"][0]
        distances = results.get("distances", [[]])[0]
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]

        for i, id_ in enumerate(ids):
            # Chroma는 distance 반환, cosine distance를 similarity로 변환
            # cosine distance = 1 - cosine similarity
            distance = distances[i] if i < len(distances) else 0
            score = 1 - distance  # similarity score

            formatted.append({
                "id": id_,
                "score": score,
                "document": documents[i] if i < len(documents) else "",
                "metadata": metadatas[i] if i < len(metadatas) else {}
            })

        return formatted

    def delete_video(self, video_id: str) -> bool:
        """영상 관련 모든 벡터 삭제"""
        # 해당 video_id의 모든 문서 조회
        results = self.video_collection.get(
            where={"video_id": video_id},
            include=[]
        )

        if results and results.get("ids"):
            self.video_collection.delete(ids=results["ids"])

        return True

    def delete_notion_documents(
        self,
        user_id: str,
        page_ids: Optional[List[str]] = None
    ) -> bool:
        """
        Notion 문서 벡터 삭제

        Args:
            user_id: 사용자 식별자
            page_ids: 삭제할 페이지 ID 리스트 (None이면 전체 삭제)
        """
        if page_ids:
            vector_ids = [f"notion_{user_id}_{page_id}" for page_id in page_ids]
            self.notion_collection.delete(ids=vector_ids)
        else:
            # 해당 사용자의 모든 문서 삭제
            results = self.notion_collection.get(
                where={"user_id": user_id},
                include=[]
            )
            if results and results.get("ids"):
                self.notion_collection.delete(ids=results["ids"])

        return True

    def get_collection_stats(self) -> Dict[str, int]:
        """컬렉션 통계 조회"""
        return {
            "video_count": self.video_collection.count(),
            "notion_count": self.notion_collection.count()
        }
