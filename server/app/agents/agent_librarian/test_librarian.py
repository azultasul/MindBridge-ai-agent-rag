"""
Agent Librarian 테스트

실행 방법:
    cd server
    uv run python -m app.agents.agent_librarian.test_librarian
"""

import os

# API 키 설정 (테스트 전 입력 필요)
OPENAI_API_KEY = "여기에_API_키_입력"
os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY

from app.agents.agent_librarian.services.chroma_service import ChromaService
from app.agents.agent_librarian.services.embedding_service import EmbeddingService
from app.agents.agent_librarian.services.reranker_service import RerankerService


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
            "start": 0.12,
            "end": 300.28,
            "text": "지금이 영상을 보고 있는 순간에도 누군가는 여러분보다 열배 더 빠르게 코드를 작성하고 있어요."
        },
        {
            "start": 300.28,
            "end": 398.68,
            "text": "여러분이 버그 하나 잡는데 30분씩 헤매고 있을 때 그들은 이미 배포를 마치고 퇴근 준비를 하고 있습니다."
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
            "content": "코딩 효율성을 높이는 방법들에 대해 정리합니다. 첫째, 자동화 도구를 활용하세요. 반복적인 작업은 스크립트로 자동화하면 시간을 절약할 수 있습니다. 둘째, 코드 리뷰를 통해 품질을 높이세요. 동료의 피드백은 버그를 조기에 발견하는 데 도움이 됩니다.",
            "content_length": 200
        },
        {
            "id": "abc12345-1234-5678-abcd-123456789012",
            "title": "AI 개발 도구 정리",
            "url": "https://www.notion.so/ai-tools-abc12345",
            "snippet": "AI 기반 개발 도구들...",
            "content": "AI 기반 개발 도구들을 정리합니다. 클로드 코드는 코드 작성을 도와주는 AI 도구입니다. GitHub Copilot, ChatGPT 등 다양한 AI 도구들이 있습니다. 이러한 도구들을 활용하면 개발 생산성을 크게 높일 수 있습니다.",
            "content_length": 150
        }
    ],
    "total_count": 2,
    "error": None
}


# ============================================================
# 테스트 함수들
# ============================================================

def test_embedding_service():
    """임베딩 서비스 테스트"""
    print("\n" + "=" * 60)
    print("1. Bi-Encoder 임베딩 서비스 테스트")
    print("=" * 60)

    embedding = EmbeddingService()

    # 단일 텍스트 임베딩
    text = "클로드 코드로 코딩 효율성을 높이는 방법"
    vector = embedding.encode(text)

    print(f"   텍스트: {text}")
    print(f"   벡터 차원: {len(vector)}")
    print(f"   벡터 샘플: [{vector[0]:.4f}, {vector[1]:.4f}, ...]")

    # 배치 임베딩
    texts = ["첫 번째 텍스트", "두 번째 텍스트"]
    vectors = embedding.encode_batch(texts)

    print(f"   배치 임베딩 수: {len(vectors)}")
    print("   ✅ 임베딩 서비스 테스트 완료")


def test_chroma_service():
    """ChromaDB 서비스 테스트"""
    print("\n" + "=" * 60)
    print("2. ChromaDB 서비스 테스트")
    print("=" * 60)

    chroma = ChromaService()
    embedding = EmbeddingService()

    # 초기화
    chroma.reset()

    # 영상 청크 저장
    video_id = VIDEO_ANALYSIS_RESULT["metadata"]["video_id"]
    video_title = VIDEO_ANALYSIS_RESULT["metadata"]["title"]
    keywords = VIDEO_ANALYSIS_RESULT["keywords"]
    chunks = VIDEO_ANALYSIS_RESULT["transcript_chunks"]

    chunk_texts = [c["text"] for c in chunks]
    embeddings = embedding.encode_batch(chunk_texts)

    stored = chroma.add_video_chunks(
        video_id=video_id,
        video_title=video_title,
        keywords=keywords,
        chunks=chunks,
        embeddings=embeddings
    )

    print(f"   영상 청크 저장: {stored}개")

    # 노션 청크 저장
    for doc in NOTION_SYNC_RESULT["results"]:
        doc_chunks = [doc["content"]]  # 간단히 전체 content를 1개 청크로
        doc_embeddings = embedding.encode_batch(doc_chunks)

        chroma.add_notion_chunks(
            ndoc_id=doc["id"],
            ndoc_title=doc["title"],
            url=doc["url"],
            chunks=doc_chunks,
            embeddings=doc_embeddings,
            total_count=NOTION_SYNC_RESULT["total_count"]
        )

    print(f"   노션 문서 저장: {len(NOTION_SYNC_RESULT['results'])}개")

    # 통계 확인
    stats = chroma.get_stats()
    print(f"   video_chunks_count: {stats['video_chunks_count']}")
    print(f"   notion_chunks_count: {stats['notion_chunks_count']}")

    # 검색 테스트
    query = "코딩 효율성"
    query_embedding = embedding.encode(query)

    video_results = chroma.search_video_chunks(query_embedding, top_k=2)
    notion_results = chroma.search_notion_chunks(query_embedding, top_k=2)

    print(f"   영상 검색 결과: {len(video_results)}개")
    print(f"   노션 검색 결과: {len(notion_results)}개")

    print("   ✅ ChromaDB 서비스 테스트 완료")

    return chroma, embedding


def test_reranker_service(chroma, embedding):
    """Cross-Encoder 리랭커 테스트"""
    print("\n" + "=" * 60)
    print("3. Cross-Encoder 리랭커 서비스 테스트")
    print("=" * 60)

    reranker = RerankerService()

    # 후보 문서 가져오기
    query = "코딩을 더 빠르게 하는 방법"
    query_embedding = embedding.encode(query)

    candidates = []
    candidates.extend(chroma.search_video_chunks(query_embedding, top_k=3))
    candidates.extend(chroma.search_notion_chunks(query_embedding, top_k=3))

    print(f"   후보 문서 수: {len(candidates)}")

    # 리랭킹
    reranked = reranker.rerank(query, candidates, top_k=3)

    print(f"   리랭킹 후 Top 3:")
    for i, doc in enumerate(reranked):
        score = doc.get("rerank_score", 0)
        text = doc.get("document", "")[:50]
        print(f"   {i+1}. score={score:.4f}, text={text}...")

    print("   ✅ 리랭커 서비스 테스트 완료")


def test_full_pipeline():
    """전체 파이프라인 테스트"""
    print("\n" + "=" * 60)
    print("4. 전체 파이프라인 테스트")
    print("=" * 60)

    # 주의: tools.py의 함수들은 상대 import를 사용하므로
    # 직접 import하지 않고 로직을 여기서 재현

    chroma = ChromaService()
    embedding = EmbeddingService()
    reranker = RerankerService()

    # 초기화
    chroma.reset()

    # 1. 영상 분석 결과 저장
    print("\n   [1] 영상 분석 결과 저장")
    video_id = VIDEO_ANALYSIS_RESULT["metadata"]["video_id"]
    video_title = VIDEO_ANALYSIS_RESULT["metadata"]["title"]
    keywords = VIDEO_ANALYSIS_RESULT["keywords"]
    chunks = VIDEO_ANALYSIS_RESULT["transcript_chunks"]

    chunk_texts = [c["text"] for c in chunks]
    embeddings = embedding.encode_batch(chunk_texts)

    stored = chroma.add_video_chunks(
        video_id=video_id,
        video_title=video_title,
        keywords=keywords,
        chunks=chunks,
        embeddings=embeddings
    )
    print(f"       영상 청크 {stored}개 저장 완료")

    # 2. 노션 문서 저장
    print("\n   [2] 노션 문서 저장")
    for doc in NOTION_SYNC_RESULT["results"]:
        # 청크 분할 (500자 단위)
        content = doc["content"]
        doc_chunks = []
        for i in range(0, len(content), 500):
            doc_chunks.append(content[i:i+500])

        doc_embeddings = embedding.encode_batch(doc_chunks)

        chroma.add_notion_chunks(
            ndoc_id=doc["id"],
            ndoc_title=doc["title"],
            url=doc["url"],
            chunks=doc_chunks,
            embeddings=doc_embeddings,
            total_count=NOTION_SYNC_RESULT["total_count"]
        )
        print(f"       '{doc['title']}' - {len(doc_chunks)}개 청크 저장")

    stats = chroma.get_stats()
    print(f"       총 저장: video={stats['video_chunks_count']}, notion={stats['notion_chunks_count']}")

    # 3. 관련 문서 추천
    print("\n   [3] 관련 문서 추천")
    keywords_text = " ".join(keywords)
    keywords_embedding = embedding.encode(keywords_text)

    # 키워드 기반 검색
    notion_results = chroma.search_notion_by_keyword_filter(
        query_embedding=keywords_embedding,
        keywords=keywords,
        top_k=5
    )

    print(f"       추천 문서 {len(notion_results)}개:")
    for i, result in enumerate(notion_results[:3]):
        title = result.get("metadata", {}).get("ndoc_title", "")
        score = result.get("score", 0)
        print(f"       {i+1}. {title} (score={score:.4f})")

    # 4. RAG 채팅
    print("\n   [4] RAG 채팅 (LLM 호출)")
    query = "클로드 코드를 사용하면 어떤 점이 좋나요?"
    query_embedding = embedding.encode(query)

    # Bi-Encoder 검색
    video_results = chroma.search_video_chunks(query_embedding, top_k=5)
    notion_results = chroma.search_notion_chunks(query_embedding, top_k=5)

    candidates = video_results + notion_results

    # Cross-Encoder 리랭킹
    reranked = reranker.rerank(query, candidates, top_k=5)

    print(f"       질문: {query}")
    print(f"       후보 {len(candidates)}개 → 리랭킹 후 {len(reranked)}개")

    # (LLM 호출은 API 키가 필요하므로 스킵)
    if OPENAI_API_KEY != "여기에_API_키_입력":
        from langchain_openai import ChatOpenAI
        from langchain_core.messages import SystemMessage, HumanMessage

        context = "\n".join([doc.get("document", "") for doc in reranked])

        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
        messages = [
            SystemMessage(content=f"컨텍스트:\n{context}\n\n위 내용을 바탕으로 질문에 답하세요."),
            HumanMessage(content=query)
        ]

        response = llm.invoke(messages)
        print(f"       답변: {response.content[:100]}...")
    else:
        print("       (LLM 호출 스킵 - API 키 필요)")

    print("\n   ✅ 전체 파이프라인 테스트 완료")


# ============================================================
# 메인 실행
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("Agent Librarian 테스트")
    print("=" * 60)

    try:
        # 1. 임베딩 서비스 테스트
        test_embedding_service()

        # 2. ChromaDB 서비스 테스트
        chroma, embedding = test_chroma_service()

        # 3. 리랭커 서비스 테스트
        test_reranker_service(chroma, embedding)

        # 4. 전체 파이프라인 테스트
        test_full_pipeline()

        print("\n" + "=" * 60)
        print("모든 테스트 완료!")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ 테스트 실패: {e}")
        import traceback
        traceback.print_exc()
