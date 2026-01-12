"""엔드투엔드 벡터 DB 테스트."""

import asyncio
from app.agents.video_analyst.graph import run_video_analyst
from app.agents.chatbot.graph import run_chatbot
from app.services.vector_store import VectorStore

def test_video_analysis_and_vectordb():
    """영상 분석 -> 벡터 DB 저장 -> 챗봇 검색 테스트"""

    # 짧은 테스트 영상 (자막이 있는 공개 영상)
    test_video_url = "https://www.youtube.com/watch?v=jNQXAC9IVRw"  # "Me at the zoo" - First YouTube video with subtitles

    print("="*60)
    print("1️⃣  영상 분석 시작...")
    print("="*60)

    result = run_video_analyst(test_video_url)

    if not result.get("success"):
        print(f"❌ 분석 실패: {result.get('error')}")
        return

    print(f"✅ 분석 성공!")
    print(f"   - 제목: {result['metadata']['title']}")
    print(f"   - 채널: {result['metadata']['channel']}")
    print(f"   - Video ID: {result['metadata']['video_id']}")
    print(f"   - 자막 청크: {len(result['transcript_chunks'])}개")

    # 벡터 DB 확인
    print("\n" + "="*60)
    print("2️⃣  벡터 DB 확인...")
    print("="*60)

    vector_store = VectorStore()
    stats = vector_store.get_stats()

    print(f"✅ 벡터 DB 통계:")
    print(f"   - 영상 청크 수: {stats['video_chunks_count']}")
    print(f"   - Notion 청크 수: {stats['notion_chunks_count']}")

    if stats['video_chunks_count'] == 0:
        print("\n❌ 벡터 DB가 비어있습니다!")
        print("   벡터 저장 노드가 실행되지 않았을 수 있습니다.")
        return

    # 샘플 데이터 확인
    collection = vector_store.video_collection
    sample = collection.peek(limit=3)

    print(f"\n📦 샘플 데이터:")
    for i, (doc_id, doc, metadata) in enumerate(zip(
        sample['ids'][:3],
        sample['documents'][:3],
        sample['metadatas'][:3]
    )):
        print(f"\n   청크 {i+1}:")
        print(f"   - ID: {doc_id}")
        print(f"   - 타임스탬프: {metadata.get('formatted_timestamp')}")
        print(f"   - 텍스트: {doc[:80]}...")

    # 챗봇 검색 테스트
    print("\n" + "="*60)
    print("3️⃣  챗봇 RAG 검색 테스트...")
    print("="*60)

    video_id = result['metadata']['video_id']
    test_query = "Claude Code"

    print(f"🔍 검색 쿼리: '{test_query}'")

    search_results = vector_store.search_by_query(
        query=test_query,
        video_id=video_id,
        top_k=3
    )

    print(f"\n✅ 검색 결과: {len(search_results)}개")

    for i, search_result in enumerate(search_results):
        print(f"\n   결과 {i+1}:")
        print(f"   - 유사도 점수: {search_result['score']:.4f}")
        print(f"   - 타임스탬프: {search_result['timestamp']}")
        print(f"   - 링크: {search_result['timestamp_link']}")
        print(f"   - 텍스트: {search_result['text'][:100]}...")

    # 챗봇 응답 테스트
    print("\n" + "="*60)
    print("4️⃣  챗봇 응답 테스트...")
    print("="*60)

    metadata = result.get('metadata', {})
    summary = result.get('summary', {})

    video_context = {
        "video_id": metadata.get('video_id', ''),
        "video_title": metadata.get('title', ''),
        "video_channel": metadata.get('channel', ''),
        "video_summary": summary.get('one_line_summary', ''),
        "related_docs": [],
    }

    test_question = "이 영상에서 무엇을 볼 수 있나요?"
    print(f"💬 질문: {test_question}")

    response = run_chatbot(
        message=test_question,
        video_context=video_context,
        chat_history=[]
    )

    print(f"\n🤖 챗봇 응답:")
    print(f"   {response[:500]}...")

    print("\n" + "="*60)
    print("✅ 모든 테스트 완료!")
    print("="*60)

if __name__ == "__main__":
    test_video_analysis_and_vectordb()
