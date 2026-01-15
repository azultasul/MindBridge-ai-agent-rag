"""RAG 파이프라인 디버깅 스크립트

노션 데이터가 검색되는지 확인합니다.
실행: cd server && uv run python test_rag_debug.py
"""

from app.services.vector_store import VectorStore
from app.agents.agent_librarian.services.rag import RAG


def debug_rag():
    print("=" * 60)
    print("RAG 디버깅")
    print("=" * 60)

    # 1. VectorStore 상태 확인
    store = VectorStore()
    stats = store.get_stats()
    print(f"\n[1] VectorStore 상태:")
    print(f"    - 영상 청크: {stats['video_chunks_count']}개")
    print(f"    - 노션 청크: {stats['notion_chunks_count']}개")

    if stats['notion_chunks_count'] == 0:
        print("\n    ⚠️  노션 데이터가 없습니다! 동기화가 필요합니다.")
        return

    # 1-1. 저장된 노션 페이지 목록 확인
    print(f"\n[1-1] 저장된 노션 페이지 목록:")
    notion_collection = store.notion_collection
    all_notion_data = notion_collection.get(include=["metadatas"])

    # 고유한 노션 페이지 제목 추출
    unique_pages = {}
    for metadata in all_notion_data.get("metadatas", []):
        ndoc_id = metadata.get("ndoc_id", "unknown")
        title = metadata.get("ndoc_title", "제목 없음")
        if ndoc_id not in unique_pages:
            unique_pages[ndoc_id] = title

    print(f"    총 {len(unique_pages)}개 노션 페이지가 저장됨:")
    for i, (ndoc_id, title) in enumerate(unique_pages.items(), 1):
        # 해당 페이지의 청크 수 계산
        chunk_count = sum(1 for m in all_notion_data.get("metadatas", []) if m.get("ndoc_id") == ndoc_id)
        print(f"      {i}. [{title}] - {chunk_count}개 청크")

    # 2. Bi-Encoder 검색 테스트
    query = "transformer"
    print(f"\n[2] Bi-Encoder 검색 (query='{query}'):")

    # 영상 검색
    video_results = store.search_video_chunks(query=query, top_k=10)
    print(f"    - 영상 결과: {len(video_results)}개")
    for i, r in enumerate(video_results):
        print(f"      {i+1}. score={r['score']:.4f} | {r['document'][:50]}...")

    # 노션 검색
    notion_results = store.search_notion_chunks(query=query, top_k=10)
    print(f"    - 노션 결과: {len(notion_results)}개")
    for i, r in enumerate(notion_results):
        metadata = r.get('metadata', {})
        title = metadata.get('ndoc_title', '제목 없음')
        print(f"      {i+1}. score={r['score']:.4f} | [{title}] {r['document'][:40]}...")

    # 3. RAG 전체 파이프라인 테스트
    print(f"\n[3] RAG 전체 파이프라인 (Cross-Encoder 포함):")
    rag = RAG(store)
    results = rag.retrieve(query=query, top_k=10)

    video_count = sum(1 for r in results if r.get('source_type') == 'video')
    notion_count = sum(1 for r in results if r.get('source_type') == 'notion')

    print(f"    - 최종 결과: 영상 {video_count}개, 노션 {notion_count}개")
    print(f"\n    상세 결과:")
    for i, r in enumerate(results):
        source = r.get('source_type', 'unknown')
        score = r.get('score', 0)
        rerank = r.get('rerank_score', 0)
        metadata = r.get('metadata', {})

        if source == 'notion':
            title = metadata.get('ndoc_title', '제목 없음')
            doc = r.get('document', '')[:40]
            print(f"      {i+1}. [{source}] bi={score:.4f} cross={rerank:.4f} | [{title}] {doc}...")
        else:
            timestamp = metadata.get('formatted_timestamp', '00:00')
            doc = r.get('document', '')[:40]
            print(f"      {i+1}. [{source}] bi={score:.4f} cross={rerank:.4f} | [{timestamp}] {doc}...")

    print("\n" + "=" * 60)
    if notion_count == 0:
        print("⚠️  노션 결과가 최종 결과에 포함되지 않았습니다.")
        print("   → Cross-Encoder에서 노션 점수가 낮아 제외된 것으로 보입니다.")
    else:
        print(f"✅ 노션 결과 {notion_count}개가 포함되었습니다.")


if __name__ == "__main__":
    debug_rag()
