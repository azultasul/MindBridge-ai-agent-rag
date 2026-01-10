"""
전체 흐름 테스트

1. 영상 분석 결과 → 벡터 DB 저장
2. 노션 문서 → 벡터 DB 저장
3. RAG 검색 테스트
4. Chatbot RAG 통합 테스트

실행 방법:
    cd server
    uv run python -m app.agents.agent_librarian.test_full_flow
"""

import os

# API 키 설정 (테스트 전 입력 필요)
OPENAI_API_KEY = "여기에_API_키_입력"
os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY

from app.agents.agent_librarian.tools import (
    store_video_analysis,
    store_notion_documents,
    search_for_chat,
    get_stats,
    reset_db,
)


# ============================================================
# 테스트 데이터
# ============================================================

VIDEO_ANALYSIS_RESULT = {
    "success": True,
    "error": None,
    "metadata": {
        "video_id": "DTZOmJQKpNQ",
        "title": "클로드 코드 창시자가 직접 알려주는 클로드 코드 꿀팁 13가지",
        "channel": "코드팩토리",
        "duration": 416,
        "thumbnail_url": "https://i.ytimg.com/vi/DTZOmJQKpNQ/maxresdefault.jpg",
        "published_at": "20260105"
    },
    "summary": {
        "one_line_summary": "클로드 코드 창시자가 제시하는 13가지 꿀팁으로 코딩 효율성을 극대화하는 방법을 소개합니다.",
        "sections": []
    },
    "keywords": ["클로드 코드", "코딩 효율성", "꿀팁"],
    "transcript_chunks": [
        {
            "start": 0.0,
            "end": 60.0,
            "text": "지금이 영상을 보고 있는 순간에도 누군가는 여러분보다 열배 더 빠르게 코드를 작성하고 있어요. 클로드 코드를 활용하면 개발 생산성을 크게 높일 수 있습니다."
        },
        {
            "start": 60.0,
            "end": 120.0,
            "text": "첫 번째 팁은 병렬 실행입니다. 로컬에서 다섯 개의 클로드를 동시에 실행할 수 있어요. 이렇게 하면 작업 속도가 훨씬 빨라집니다."
        },
        {
            "start": 120.0,
            "end": 180.0,
            "text": "두 번째 팁은 항상 큰 모델을 사용하는 것입니다. 오퍼스 4.5를 사용하면 더 정확한 결과를 얻을 수 있습니다."
        }
    ]
}

NOTION_SYNC_RESULT = {
    "success": True,
    "results": [
        {
            "id": "942b68ad-f257-487b-b844-96ee5b7a5c33",
            "title": "코딩 생산성 향상 팁",
            "url": "https://www.notion.so/coding-tips-942b68ad",
            "snippet": "코딩 효율성을 높이는 방법들...",
            "content": "코딩 효율성을 높이는 방법들에 대해 정리합니다. 첫째, 자동화 도구를 활용하세요. 반복적인 작업은 스크립트로 자동화하면 시간을 절약할 수 있습니다. 둘째, 코드 리뷰를 통해 품질을 높이세요. 동료의 피드백은 버그를 조기에 발견하는 데 도움이 됩니다. 셋째, AI 도구를 적극 활용하세요.",
            "content_length": 200
        },
        {
            "id": "abc12345-1234-5678-abcd-123456789012",
            "title": "AI 개발 도구 정리",
            "url": "https://www.notion.so/ai-tools-abc12345",
            "snippet": "AI 기반 개발 도구들...",
            "content": "AI 기반 개발 도구들을 정리합니다. 클로드 코드는 코드 작성을 도와주는 AI 도구입니다. GitHub Copilot, ChatGPT 등 다양한 AI 도구들이 있습니다. 이러한 도구들을 활용하면 개발 생산성을 크게 높일 수 있습니다. 특히 클로드 코드는 병렬 실행을 지원하여 더욱 효율적입니다.",
            "content_length": 180
        }
    ],
    "total_count": 2,
    "error": None
}


# ============================================================
# 테스트 실행
# ============================================================

def main():
    print("=" * 60)
    print("전체 흐름 테스트")
    print("=" * 60)

    # 1. 벡터 DB 초기화
    print("\n[1] 벡터 DB 초기화")
    reset_db()
    stats = get_stats()
    print(f"    video_chunks: {stats['video_chunks_count']}")
    print(f"    notion_chunks: {stats['notion_chunks_count']}")

    # 2. 영상 분석 결과 저장
    print("\n[2] 영상 분석 결과 저장")
    result = store_video_analysis(VIDEO_ANALYSIS_RESULT)
    print(f"    success: {result['success']}")
    print(f"    chunks_stored: {result['chunks_stored']}")
    if result.get('error'):
        print(f"    error: {result['error']}")

    # 3. 노션 문서 저장
    print("\n[3] 노션 문서 저장")
    result = store_notion_documents(NOTION_SYNC_RESULT)
    print(f"    success: {result['success']}")
    print(f"    docs_stored: {result['docs_stored']}")
    print(f"    chunks_stored: {result['chunks_stored']}")
    if result.get('error'):
        print(f"    error: {result['error']}")

    # 4. 저장 후 통계
    print("\n[4] 저장 후 벡터 DB 통계")
    stats = get_stats()
    print(f"    video_chunks: {stats['video_chunks_count']}")
    print(f"    notion_chunks: {stats['notion_chunks_count']}")

    # 5. RAG 검색 테스트
    print("\n[5] RAG 검색 테스트")

    test_queries = [
        "클로드 코드를 사용하면 어떤 점이 좋나요?",
        "병렬 실행은 어떻게 하나요?",
        "코딩 생산성을 높이는 방법은?"
    ]

    for query in test_queries:
        print(f"\n    질문: {query}")
        results = search_for_chat(query=query, top_k=3)
        print(f"    검색 결과: {len(results)}개")

        for i, doc in enumerate(results):
            source = doc.get("source_type", "unknown")
            score = doc.get("rerank_score", 0)
            text = doc.get("document", "")[:50]
            print(f"      [{i+1}] {source} (score={score:.2f}): {text}...")

    # 6. Chatbot 통합 테스트 (LLM 호출)
    print("\n[6] Chatbot RAG 통합 테스트")

    if OPENAI_API_KEY != "여기에_API_키_입력":
        from app.agents.chatbot.graph import run_chatbot

        video_context = {
            "video_id": VIDEO_ANALYSIS_RESULT["metadata"]["video_id"],
            "video_title": VIDEO_ANALYSIS_RESULT["metadata"]["title"],
            "video_channel": VIDEO_ANALYSIS_RESULT["metadata"]["channel"],
            "video_summary": VIDEO_ANALYSIS_RESULT["summary"]["one_line_summary"],
            "transcript": "\n".join([c["text"] for c in VIDEO_ANALYSIS_RESULT["transcript_chunks"]])
        }

        query = "클로드 코드의 장점이 뭐야?"
        print(f"    질문: {query}")

        response = run_chatbot(
            message=query,
            video_context=video_context,
            chat_history=[]
        )

        print(f"    답변: {response[:200]}...")
    else:
        print("    (LLM 호출 스킵 - API 키 필요)")
        print("    테스트 파일 상단의 OPENAI_API_KEY를 설정하세요.")

    print("\n" + "=" * 60)
    print("테스트 완료!")
    print("=" * 60)


if __name__ == "__main__":
    main()
