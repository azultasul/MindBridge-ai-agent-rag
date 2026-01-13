"""VectorStore - 벡터 데이터베이스 관리.

ChromaDB 기반 벡터 저장소 (Persistent)
- video_chunks: 영상 자막 청크
- notion_chunks: 노션 문서 청크

임베딩 모델: sentence-transformers/all-MiniLM-L6-v2 (384차원)
"""

from pathlib import Path
from typing import List, Dict, Any, Optional

import chromadb
from sentence_transformers import SentenceTransformer

from app.services.youtube import chunk_for_vector_db, format_timestamp


# ChromaDB 저장 경로 (server/chroma_db)
CHROMA_DB_PATH = Path(__file__).parent.parent.parent / "chroma_db"


class VectorStore:
    """벡터 저장소 (ChromaDB 기반, 싱글톤, 영구 저장)."""

    _instance = None

    # 컬렉션 이름
    COLLECTION_VIDEO_CHUNKS = "video_chunks"
    COLLECTION_NOTION_CHUNKS = "notion_chunks"

    # 임베딩 모델
    EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

    def __new__(cls):
        """싱글톤 인스턴스 생성."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    # 영구 저장소 경로
    PERSIST_DIRECTORY = ".chroma_db"

    def __init__(self):
        """ChromaDB Persistent 클라이언트 및 임베딩 모델 초기화."""
        if self._initialized:
            return

        # 저장 디렉토리 생성
        CHROMA_DB_PATH.mkdir(parents=True, exist_ok=True)

        # Persistent 클라이언트 (서버 재시작 후에도 데이터 유지)
        self.client = chromadb.PersistentClient(
            path=str(CHROMA_DB_PATH),
            settings=chromadb.Settings(anonymized_telemetry=False),
        )

        self._video_collection = None
        self._notion_collection = None
        self._embedding_model = None

        self._initialized = True
        print(f"[VectorStore] Initialized with persistent storage at {CHROMA_DB_PATH}")

    @property
    def embedding_model(self):
        """임베딩 모델 (지연 초기화)."""
        if self._embedding_model is None:
            self._embedding_model = SentenceTransformer(self.EMBEDDING_MODEL)
        return self._embedding_model

    # ============================================================
    # 임베딩 메서드
    # ============================================================

    def embed(self, text: str) -> List[float]:
        """단일 텍스트를 임베딩 벡터로 변환."""
        embedding = self.embedding_model.encode(text, convert_to_numpy=True)
        return embedding.tolist()

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """여러 텍스트를 배치로 임베딩 벡터로 변환."""
        if not texts:
            return []
        embeddings = self.embedding_model.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()

    @property
    def video_collection(self):
        """영상 청크 컬렉션 (지연 초기화)."""
        if self._video_collection is None:
            self._video_collection = self.client.get_or_create_collection(
                name=self.COLLECTION_VIDEO_CHUNKS,
                metadata={"hnsw:space": "cosine"},
            )
        return self._video_collection

    @property
    def notion_collection(self):
        """노션 청크 컬렉션 (지연 초기화)."""
        if self._notion_collection is None:
            self._notion_collection = self.client.get_or_create_collection(
                name=self.COLLECTION_NOTION_CHUNKS,
                metadata={"hnsw:space": "cosine"},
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
        video_channel: str = "",
    ) -> int:
        """영상 자막 청크를 벡터 DB에 저장 (내부에서 임베딩 생성)."""
        if not chunks:
            return 0

        ids = []
        documents = []
        metadatas = []

        keywords_str = ", ".join(keywords) if keywords else ""

        for i, chunk in enumerate(chunks):
            if "metadata" in chunk:
                metadata = chunk.get("metadata", {}).copy()
                text = chunk.get("text", "")
            else:
                metadata = {
                    "video_id": video_id,
                    "video_title": video_title,
                    "video_channel": video_channel,
                    "keywords": keywords_str,
                    "chunk_index": i,
                    "start": chunk.get("start", 0),
                    "end": chunk.get("end", 0),
                    "type": "video_chunk",
                }
                text = chunk.get("text", "")

            metadata.setdefault("video_id", video_id)
            metadata.setdefault("video_title", video_title)
            metadata.setdefault("video_channel", video_channel)
            metadata.setdefault("keywords", keywords_str)
            metadata.setdefault("chunk_index", i)
            metadata.setdefault("type", "video_chunk")

            start_time = metadata.get("start", 0)
            if "formatted_timestamp" not in metadata:
                metadata["formatted_timestamp"] = format_timestamp(start_time)
            if "timestamp_link" not in metadata:
                metadata["timestamp_link"] = f"https://youtu.be/{video_id}?t={int(start_time)}"

            chunk_id = metadata.get("segment_id") or f"video_{video_id}_chunk_{i}"

            ids.append(chunk_id)
            documents.append(text)
            metadatas.append(metadata)

        embeddings = self.embed_batch(documents)

        if not embeddings:
            return 0

        self.video_collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

        return len(ids)

    def add_video_transcript(
        self,
        video_id: str,
        segments: list,
        metadata: dict,
        keywords: List[str] = None,
    ) -> int:
        """자막 세그먼트를 청킹해 벡터 DB에 저장 (타임스탬프 포함)."""
        chunks = chunk_for_vector_db(segments, video_id, metadata)
        if not chunks:
            return 0

        self.delete_video(video_id)

        return self.add_video_chunks(
            video_id=video_id,
            video_title=metadata.get("title", ""),
            video_channel=metadata.get("channel", ""),
            keywords=keywords or [],
            chunks=chunks,
        )

    def search_video_chunks(
        self,
        query: str,
        top_k: int = 10,
        video_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """영상 청크에서 유사한 벡터 검색 (내부에서 쿼리 임베딩 생성)."""
        if not query:
            return []

        query_embedding = self.embed(query)

        where_filter = None
        if video_id:
            where_filter = {"video_id": video_id}

        results = self.video_collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        return self._format_results(results)

    def search_by_query(
        self,
        query: str,
        video_id: Optional[str] = None,
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """사용자 질문과 관련된 자막 세그먼트를 검색합니다 (타임스탬프 포함)."""
        results = self.search_video_chunks(
            query=query,
            top_k=top_k,
            video_id=video_id,
        )

        formatted_results = []
        for item in results:
            metadata = item.get("metadata", {})
            start_time = metadata.get("start", 0.0)
            formatted_results.append({
                "text": item.get("document", ""),
                "score": float(item.get("score", 0)),
                "timestamp": metadata.get("formatted_timestamp", format_timestamp(start_time)),
                "timestamp_link": metadata.get("timestamp_link", f"https://youtu.be/{metadata.get('video_id', '')}?t={int(start_time)}"),
                "start": start_time,
                "video_title": metadata.get("video_title", ""),
                "video_channel": metadata.get("video_channel", ""),
            })

        return formatted_results

    def get_video_info(self, video_id: str) -> Optional[Dict[str, Any]]:
        """video_id로 저장된 영상 정보 조회."""
        try:
            print(f"[VectorStore] get_video_info 호출: video_id={video_id}")
            print(f"[VectorStore] video_collection 청크 수: {self.video_collection.count()}")

            results = self.video_collection.get(
                where={"video_id": video_id},
                include=["documents", "metadatas"],
            )

            print(f"[VectorStore] 조회 결과: ids={len(results.get('ids', []))}개")

            if not results or not results.get("ids"):
                return None

            documents = results.get("documents", [])
            metadatas = results.get("metadatas", [])

            if not metadatas:
                return None

            first_meta = metadatas[0]
            keywords_str = first_meta.get("keywords", "")
            keywords = [k.strip() for k in keywords_str.split(",") if k.strip()]

            transcript_chunks = [
                {"text": doc, "start": meta.get("start", 0), "end": meta.get("end", 0)}
                for doc, meta in zip(documents, metadatas)
            ]

            return {
                "success": True,
                "keywords": keywords,
                "transcript_chunks": transcript_chunks,
            }
        except Exception:
            return None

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
        """노션 문서 청크를 벡터 DB에 저장 (내부에서 임베딩 생성)."""
        if not chunks:
            return 0

        # 기존 청크 삭제 (업데이트 시 중복 방지)
        self.delete_notion_doc(ndoc_id)

        ids = []
        documents = []
        metadatas = []

        # ndoc_id에서 하이픈 제거한 전체 ID 사용 (충돌 방지)
        clean_ndoc_id = ndoc_id.replace('-', '')

        for i, chunk_text in enumerate(chunks):
            chunk_id = f"notion_{clean_ndoc_id}_chunk_{i}"
            ids.append(chunk_id)
            # 타이틀을 청크 앞에 추가하여 임베딩 (타이틀 기반 검색 지원)
            doc_text = f"[{ndoc_title}] {chunk_text}" if ndoc_title else chunk_text
            documents.append(doc_text)
            metadatas.append({
                "ndoc_id": ndoc_id,
                "ndoc_title": ndoc_title,
                "url": url,
                "chunk_index": i,
                "type": "notion_chunk",
            })

        embeddings = self.embed_batch(documents)

        if not embeddings:
            return 0

        self.notion_collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

        return len(ids)

    def search_notion_chunks(
        self,
        query: str,
        top_k: int = 10,
        ndoc_id: Optional[str | List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """노션 청크에서 유사한 벡터 검색 (내부에서 쿼리 임베딩 생성)."""
        if not query:
            return []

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
            include=["documents", "metadatas", "distances"],
        )

        return self._format_results(results)

    def search_notion_by_keyword_filter(
        self,
        query: str,
        keywords: List[str],
        top_k: int = 10,
    ) -> List[Dict[str, Any]]:
        """키워드 기반 필터링 후 노션 청크 검색 (내부에서 쿼리 임베딩 생성)."""
        query_embedding = self.embed(query)

        results = self.notion_collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k * 3,
            include=["documents", "metadatas", "distances"],
        )

        formatted = self._format_results(results)

        if keywords:
            filtered = []
            for item in formatted:
                doc_text = item.get("document", "").lower()
                for keyword in keywords:
                    if keyword.lower() in doc_text:
                        filtered.append(item)
                        break

            if filtered:
                return filtered[:top_k]

        return formatted[:top_k]

    # ============================================================
    # 유틸리티
    # ============================================================

    def _format_results(self, results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """ChromaDB 검색 결과를 통일된 형식으로 변환."""
        formatted = []

        if not results or not results.get("ids") or not results["ids"][0]:
            return formatted

        ids = results["ids"][0]
        distances = results.get("distances", [[]])[0]
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]

        for i, id_ in enumerate(ids):
            distance = distances[i] if i < len(distances) else 0
            score = 1 - distance

            formatted.append({
                "id": id_,
                "score": score,
                "document": documents[i] if i < len(documents) else "",
                "metadata": metadatas[i] if i < len(metadatas) else {},
            })

        return formatted

    def get_all_notion_docs(self) -> List[Dict[str, Any]]:
        """모든 노션 문서의 메타데이터 조회 (중복 제거)."""
        results = self.notion_collection.get(
            include=["metadatas"],
        )

        if not results or not results.get("ids"):
            return []

        docs_map = {}
        for metadata in results.get("metadatas", []):
            ndoc_id = metadata.get("ndoc_id")
            if ndoc_id and ndoc_id not in docs_map:
                docs_map[ndoc_id] = {
                    "ndoc_id": ndoc_id,
                    "ndoc_title": metadata.get("ndoc_title", ""),
                    "url": metadata.get("url", ""),
                }

        return list(docs_map.values())

    def delete_video(self, video_id: str) -> bool:
        """특정 영상의 모든 청크 삭제."""
        results = self.video_collection.get(
            where={"video_id": video_id},
            include=[],
        )

        if results and results.get("ids"):
            self.video_collection.delete(ids=results["ids"])

        return True

    def delete_notion_doc(self, ndoc_id: str) -> bool:
        """특정 노션 문서의 모든 청크 삭제."""
        results = self.notion_collection.get(
            where={"ndoc_id": ndoc_id},
            include=[],
        )

        if results and results.get("ids"):
            self.notion_collection.delete(ids=results["ids"])

        return True

    def get_stats(self) -> Dict[str, int]:
        """컬렉션 통계 조회."""
        return {
            "video_chunks_count": self.video_collection.count(),
            "notion_chunks_count": self.notion_collection.count(),
        }

    def reset(self):
        """모든 데이터 초기화 (컬렉션 삭제 후 재생성)."""
        # 기존 컬렉션 삭제
        try:
            self.client.delete_collection(self.COLLECTION_VIDEO_CHUNKS)
        except ValueError:
            pass  # 컬렉션이 없으면 무시

        try:
            self.client.delete_collection(self.COLLECTION_NOTION_CHUNKS)
        except ValueError:
            pass  # 컬렉션이 없으면 무시

        # 캐시 초기화 (다음 접근 시 재생성됨)
        self._video_collection = None
        self._notion_collection = None
        print("[VectorStore] All collections reset")


TranscriptVectorStore = VectorStore
