"""벡터 DB 테스트 스크립트."""

import sys
from app.services.vector_store import TranscriptVectorStore

def test_vector_db():
    """벡터 DB 상태를 확인합니다."""
    print("[1] Initializing vector store...")
    store = TranscriptVectorStore()

    print("\n[2] Checking stored data...")
    try:
        # 전체 컬렉션 데이터 확인
        collection = store.chroma._collection
        count = collection.count()
        print(f"   - Total documents in DB: {count}")

        if count > 0:
            # 샘플 데이터 확인
            results = collection.peek(limit=5)
            print(f"\n[3] Sample documents:")
            for i, (doc_id, doc, metadata) in enumerate(zip(
                results['ids'],
                results['documents'],
                results['metadatas']
            )):
                print(f"\n   Document {i+1}:")
                print(f"   - ID: {doc_id}")
                print(f"   - Video ID: {metadata.get('video_id', 'N/A')}")
                print(f"   - Timestamp: {metadata.get('formatted_timestamp', 'N/A')}")
                print(f"   - Text: {doc[:100]}...")
        else:
            print("   - Database is empty!")
            print("\n   Possible causes:")
            print("   1. No video has been analyzed yet")
            print("   2. Vector storage node is not being called")
            print("   3. Error during vector storage (check server logs)")

        # 검색 테스트
        if count > 0:
            print("\n[4] Testing search with 'Notion MCP'...")
            # 첫 번째 문서의 video_id 가져오기
            video_id = results['metadatas'][0].get('video_id')

            search_results = store.search_by_query(
                query="Notion MCP",
                video_id=video_id,
                top_k=3
            )

            print(f"   - Found {len(search_results)} results:")
            for i, result in enumerate(search_results):
                print(f"\n   Result {i+1}:")
                print(f"   - Score: {result['score']:.4f}")
                print(f"   - Timestamp: {result['timestamp']}")
                print(f"   - Text: {result['text'][:100]}...")

    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_vector_db()
