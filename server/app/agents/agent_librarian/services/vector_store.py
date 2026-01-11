"""
VectorStore - 벡터 데이터베이스 관리

ChromaDB 기반 벡터 저장소
- video_chunks: 영상 자막 청크
- notion_chunks: 노션 문서 청크

임베딩 모델: sentence-transformers/all-MiniLM-L6-v2 (384차원)
"""

from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer


class VectorStore:
    """
    벡터 저장소 (ChromaDB 기반)

    인메모리 모드로 동작하며, 영상 청크와 노션 청크를 분리하여 저장합니다.
    """

    # 컬렉션 이름
    COLLECTION_VIDEO_CHUNKS = "video_chunks"
    COLLECTION_NOTION_CHUNKS = "notion_chunks"

    # 임베딩 모델
    EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

    def __init__(self):
        """ChromaDB 인메모리 클라이언트 및 임베딩 모델 초기화"""
        self.client = chromadb.Client(Settings(
            anonymized_telemetry=False,
            allow_reset=True
        ))

        self._video_collection = None
        self._notion_collection = None

        # 임베딩 모델 초기화
        self._embedding_model = None

    @property
    def embedding_model(self):
        """임베딩 모델 (지연 초기화)"""
        if self._embedding_model is None:
            self._embedding_model = SentenceTransformer(self.EMBEDDING_MODEL)
        return self._embedding_model

    # ============================================================
    # 임베딩 메서드
    # ============================================================

    def embed(self, text: str) -> List[float]:
        """단일 텍스트를 임베딩 벡터로 변환"""
        embedding = self.embedding_model.encode(text, convert_to_numpy=True)
        return embedding.tolist()

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """여러 텍스트를 배치로 임베딩 벡터로 변환"""
        embeddings = self.embedding_model.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()

    @property
    def video_collection(self):
        """영상 청크 컬렉션 (지연 초기화)"""
        if self._video_collection is None:
            self._video_collection = self.client.get_or_create_collection(
                name=self.COLLECTION_VIDEO_CHUNKS,
                metadata={"hnsw:space": "cosine"}
            )
        return self._video_collection

    @property
    def notion_collection(self):
        """노션 청크 컬렉션 (지연 초기화)"""
        if self._notion_collection is None:
            self._notion_collection = self.client.get_or_create_collection(
                name=self.COLLECTION_NOTION_CHUNKS,
                metadata={"hnsw:space": "cosine"}
            )
        return self._notion_collection

    # ============================================================
    # 영상 청크 저장/검색
    # ============================================================

    def add_video_chunks(
        self,
        video_id: str,
        video_title: str,
        keywords: List[str],
        chunks: List[Dict[str, Any]],
    ) -> int:
        """
        영상 자막 청크를 벡터 DB에 저장 (내부에서 임베딩 생성)

        Args:
            video_id: YouTube 비디오 ID
            video_title: 영상 제목
            keywords: 키워드 리스트
            chunks: 자막 청크 리스트 [{"start": 0.0, "end": 5.0, "text": "..."}]

        Returns:
            저장된 청크 수
        """
        ids = []
        documents = []
        metadatas = []

        keywords_str = ", ".join(keywords) if keywords else ""

        for i, chunk in enumerate(chunks):
            chunk_id = f"video_{video_id}_chunk_{i}"
            ids.append(chunk_id)
            documents.append(chunk.get("text", ""))
            metadatas.append({
                "video_id": video_id,
                "video_title": video_title,
                "keywords": keywords_str,
                "chunk_index": i,
                "start": chunk.get("start", 0),
                "end": chunk.get("end", 0),
                "type": "video_chunk"
            })

        # 내부에서 임베딩 생성
        embeddings = self.embed_batch(documents)

        self.video_collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )

        return len(ids)

    def search_video_chunks(
        self,
        query: str,
        top_k: int = 10,
        video_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        영상 청크에서 유사한 벡터 검색 (내부에서 쿼리 임베딩 생성)

        Args:
            query: 검색 쿼리 텍스트
            top_k: 반환할 결과 수
            video_id: 특정 영상으로 필터 (선택)

        Returns:
            검색 결과 리스트
        """
        query_embedding = self.embed(query)

        where_filter = None
        if video_id:
            where_filter = {"video_id": video_id}

        results = self.video_collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )

        return self._format_results(results)

    # ============================================================
    # 노션 청크 저장/검색
    # ============================================================

    def add_notion_chunks(
        self,
        ndoc_id: str,
        ndoc_title: str,
        url: str,
        chunks: List[str],
    ) -> int:
        """
        노션 문서 청크를 벡터 DB에 저장 (내부에서 임베딩 생성)

        Args:
            ndoc_id: 노션 문서 ID
            ndoc_title: 문서 제목
            url: 노션 URL
            chunks: 청크 텍스트 리스트

        Returns:
            저장된 청크 수
        """
        ids = []
        documents = []
        metadatas = []

        for i, chunk_text in enumerate(chunks):
            chunk_id = f"notion_{ndoc_id.replace('-', '')[:8]}_chunk_{i}"
            ids.append(chunk_id)
            documents.append(chunk_text)
            metadatas.append({
                "ndoc_id": ndoc_id,
                "ndoc_title": ndoc_title,
                "url": url,
                "chunk_index": i,
                "type": "notion_chunk"
            })

        # 내부에서 임베딩 생성
        embeddings = self.embed_batch(documents)

        self.notion_collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )

        return len(ids)

    def search_notion_chunks(
        self,
        query: str,
        top_k: int = 10,
        ndoc_id: Optional[str | List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        노션 청크에서 유사한 벡터 검색 (내부에서 쿼리 임베딩 생성)

        Args:
            query: 검색 쿼리 텍스트
            top_k: 반환할 결과 수
            ndoc_id: 특정 문서로 필터 (str 또는 List[str])

        Returns:
            검색 결과 리스트
        """
        query_embedding = self.embed(query)

        where_filter = None
        if ndoc_id:
            if isinstance(ndoc_id, list):
                where_filter = {"ndoc_id": {"$in": ndoc_id}}
            else:
                where_filter = {"ndoc_id": ndoc_id}

        results = self.notion_collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )

        return self._format_results(results)

    def search_notion_by_keyword_filter(
        self,
        query: str,
        keywords: List[str],
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        키워드 기반 필터링 후 노션 청크 검색 (내부에서 쿼리 임베딩 생성)

        Args:
            query: 검색 쿼리 텍스트
            keywords: 필터링할 키워드 리스트
            top_k: 반환할 결과 수

        Returns:
            검색 결과 리스트
        """
        query_embedding = self.embed(query)

        # ChromaDB는 문서 내용 기반 where 필터를 지원하지 않으므로
        # 먼저 전체 검색 후 클라이언트 측에서 필터링
        results = self.notion_collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k * 3,  # 필터링을 위해 더 많이 가져옴
            include=["documents", "metadatas", "distances"]
        )

        formatted = self._format_results(results)

        # 키워드 필터링 (문서 내용에 키워드 포함 여부)
        if keywords:
            filtered = []
            for item in formatted:
                doc_text = item.get("document", "").lower()
                for keyword in keywords:
                    if keyword.lower() in doc_text:
                        filtered.append(item)
                        break

            # 필터링 결과가 없으면 전체 결과 반환 (fallback)
            if filtered:
                return filtered[:top_k]

        return formatted[:top_k]

    # ============================================================
    # 유틸리티
    # ============================================================

    def _format_results(self, results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        ChromaDB 검색 결과를 통일된 형식으로 변환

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
            # cosine distance → similarity score
            distance = distances[i] if i < len(distances) else 0
            score = 1 - distance

            formatted.append({
                "id": id_,
                "score": score,
                "document": documents[i] if i < len(documents) else "",
                "metadata": metadatas[i] if i < len(metadatas) else {}
            })

        return formatted

    def get_all_notion_docs(self) -> List[Dict[str, Any]]:
        """모든 노션 문서의 메타데이터 조회 (중복 제거)"""
        results = self.notion_collection.get(
            include=["metadatas"]
        )

        if not results or not results.get("ids"):
            return []

        # ndoc_id 기준으로 중복 제거
        docs_map = {}
        for metadata in results.get("metadatas", []):
            ndoc_id = metadata.get("ndoc_id")
            if ndoc_id and ndoc_id not in docs_map:
                docs_map[ndoc_id] = {
                    "ndoc_id": ndoc_id,
                    "ndoc_title": metadata.get("ndoc_title", ""),
                    "url": metadata.get("url", "")
                }

        return list(docs_map.values())

    def delete_video(self, video_id: str) -> bool:
        """특정 영상의 모든 청크 삭제"""
        results = self.video_collection.get(
            where={"video_id": video_id},
            include=[]
        )

        if results and results.get("ids"):
            self.video_collection.delete(ids=results["ids"])

        return True

    def delete_notion_doc(self, ndoc_id: str) -> bool:
        """특정 노션 문서의 모든 청크 삭제"""
        results = self.notion_collection.get(
            where={"ndoc_id": ndoc_id},
            include=[]
        )

        if results and results.get("ids"):
            self.notion_collection.delete(ids=results["ids"])

        return True

    def get_stats(self) -> Dict[str, int]:
        """컬렉션 통계 조회"""
        return {
            "video_chunks_count": self.video_collection.count(),
            "notion_chunks_count": self.notion_collection.count()
        }

    def reset(self):
        """모든 데이터 초기화"""
        self.client.reset()
        self._video_collection = None
        self._notion_collection = None
