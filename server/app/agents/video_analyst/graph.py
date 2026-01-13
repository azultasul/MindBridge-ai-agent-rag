"""Video Analyst 에이전트 LangGraph 정의."""

import json
import time
from functools import lru_cache
from typing import TypedDict

from langgraph.graph import END, StateGraph

from app.services.youtube import (
    extract_video_id,
    get_transcript,
    get_video_metadata,
    chunk_transcript,
    format_timestamp,
)
from app.agents.video_analyst.tools import analyze_video_combined
from app.agents.shared.formatting import (
    transform_video_summary_to_unified,
    format_summary_to_markdown,
)


class VideoAnalystState(TypedDict):
    """Video Analyst 에이전트 상태."""

    # 입력
    video_url: str

    # 중간 상태
    video_id: str
    error: str | None
    transcript_segments: list  # 원본 자막 세그먼트 (벡터 저장용)

    # 출력
    metadata: dict | None
    transcript_chunks: list[dict]
    full_transcript: str
    summary: dict | None
    keywords: list[str]
    concepts: list[dict]  # 핵심 개념 리스트
    key_moments: list[dict]  # 핵심 순간 리스트
    summary_markdown: str  # 통합 마크다운 형식 요약


def validate_url(state: VideoAnalystState) -> VideoAnalystState:
    """YouTube URL을 검증하고 video_id를 추출합니다."""
    start = time.time()
    video_id = extract_video_id(state["video_url"])

    if not video_id:
        return {
            **state,
            "error": "유효하지 않은 YouTube URL입니다.",
        }

    print(f"[1/5] validate_url: {time.time() - start:.1f}초")
    return {
        **state,
        "video_id": video_id,
        "error": None,
    }


def fetch_metadata(state: VideoAnalystState) -> VideoAnalystState:
    """영상 메타데이터를 가져옵니다."""
    if state.get("error"):
        return state

    start = time.time()
    try:
        metadata = get_video_metadata(state["video_id"])
        print(f"[2/5] fetch_metadata: {time.time() - start:.1f}초")
        return {
            **state,
            "metadata": metadata.to_dict(),
        }
    except Exception as e:
        return {
            **state,
            "error": f"메타데이터 가져오기 실패: {e}",
        }


def fetch_transcript(state: VideoAnalystState) -> VideoAnalystState:
    """영상 자막을 가져옵니다."""
    if state.get("error"):
        return state

    start = time.time()
    try:
        segments = get_transcript(state["video_id"])
        chunks = chunk_transcript(segments)

        # 전체 자막 텍스트 생성
        full_transcript = ""
        for chunk in chunks:
            timestamp = format_timestamp(chunk["start"])
            full_transcript += f"\n[{timestamp}]\n{chunk['text']}\n"

        print(f"[3/5] fetch_transcript: {time.time() - start:.1f}초")
        return {
            **state,
            "transcript_segments": segments,  # 원본 세그먼트 저장 (벡터 저장용)
            "transcript_chunks": chunks,
            "full_transcript": full_transcript.strip(),
        }
    except Exception as e:
        return {
            **state,
            "error": f"자막 가져오기 실패: {e}",
        }


def analyze_content(state: VideoAnalystState) -> VideoAnalystState:
    """영상 내용을 한 번에 분석합니다 (요약 + 키워드 + 개념 + 핵심순간)."""
    if state.get("error"):
        return state

    metadata = state["metadata"]
    transcript = state["full_transcript"]

    start = time.time()
    try:
        # 통합 분석 (1회 LLM 호출로 모든 분석 수행)
        result = analyze_video_combined(
            title=metadata["title"],
            channel=metadata["channel"],
            duration=metadata["duration"],
            transcript=transcript,
        )

        # 통합 형식으로 변환 및 마크다운 생성
        unified_summary = transform_video_summary_to_unified(
            video_summary=result["summary"],
            keywords=result["keywords"],
            concepts=result["concepts"],
            video_title=metadata["title"],
        )
        summary_markdown = format_summary_to_markdown(
            json.dumps(unified_summary, ensure_ascii=False),
            include_keywords=False,  # 영상 요약에서는 키워드 섹션 숨김
            video_id=state["video_id"],  # 타임스탬프 클릭 링크용
        )

        print(f"[4/5] analyze_content (LLM): {time.time() - start:.1f}초")
        return {
            **state,
            "summary": result["summary"],
            "keywords": result["keywords"],
            "concepts": result["concepts"],
            "key_moments": result["key_moments"],
            "summary_markdown": summary_markdown,
        }
    except Exception as e:
        return {
            **state,
            "error": f"분석 실패: {e}",
        }


def store_vectors_node(state: VideoAnalystState) -> VideoAnalystState:
    """자막을 벡터 DB에 저장합니다 (선택적 기능)."""
    if state.get("error"):
        return state

    start = time.time()
    try:
        from app.services.vector_store import VectorStore

        vector_store = VectorStore()

        # 이미 가져온 자막 세그먼트 사용 (중복 호출 방지)
        segments = state.get("transcript_segments", [])
        if not segments:
            print("[5/5] store_vectors: 세그먼트 없음, 스킵")
            return state

        # 메타데이터
        metadata = state["metadata"]

        # 벡터화 및 저장
        count = vector_store.add_video_transcript(
            video_id=state["video_id"],
            segments=segments,
            metadata=metadata,
            keywords=state.get("keywords", []),
        )

        print(f"[5/5] store_vectors: {time.time() - start:.1f}초 ({count}개 청크)")

    except Exception as e:
        # 벡터 저장 실패해도 계속 진행 (선택적 기능)
        print(f"[5/5] store_vectors 실패 (무시): {e}")

    return state


def should_continue(state: VideoAnalystState) -> str:
    """에러 발생 시 종료, 아니면 계속 진행."""
    if state.get("error"):
        return "end"
    return "continue"


def build_graph():
    """Video Analyst 그래프를 빌드합니다."""
    workflow = StateGraph(VideoAnalystState)

    # 노드 추가 (통합 분석으로 단순화)
    workflow.add_node("validate_url", validate_url)
    workflow.add_node("fetch_metadata", fetch_metadata)
    workflow.add_node("fetch_transcript", fetch_transcript)
    workflow.add_node("analyze_content", analyze_content)  # 1회 LLM 호출로 모든 분석
    workflow.add_node("store_vectors", store_vectors_node)

    # 엣지 설정
    workflow.set_entry_point("validate_url")

    workflow.add_conditional_edges(
        "validate_url",
        should_continue,
        {"continue": "fetch_metadata", "end": END},
    )

    workflow.add_conditional_edges(
        "fetch_metadata",
        should_continue,
        {"continue": "fetch_transcript", "end": END},
    )

    workflow.add_conditional_edges(
        "fetch_transcript",
        should_continue,
        {"continue": "analyze_content", "end": END},
    )

    workflow.add_conditional_edges(
        "analyze_content",
        should_continue,
        {"continue": "store_vectors", "end": END},
    )

    workflow.add_edge("store_vectors", END)

    return workflow.compile()


@lru_cache(maxsize=1)
def get_graph():
    """컴파일된 그래프를 반환합니다 (캐싱)."""
    return build_graph()


def run_video_analyst(video_url: str) -> dict:
    """Video Analyst 에이전트를 실행합니다.

    Args:
        video_url: YouTube 영상 URL

    Returns:
        분석 결과 딕셔너리
    """
    total_start = time.time()
    print(f"\n{'='*50}")
    print(f"영상 분석 시작: {video_url}")
    print(f"{'='*50}")

    graph = get_graph()

    initial_state: VideoAnalystState = {
        "video_url": video_url,
        "video_id": "",
        "error": None,
        "transcript_segments": [],
        "metadata": None,
        "transcript_chunks": [],
        "full_transcript": "",
        "summary": None,
        "keywords": [],
        "concepts": [],
        "key_moments": [],
        "summary_markdown": "",
    }

    result = graph.invoke(initial_state)

    total_time = time.time() - total_start
    print(f"{'='*50}")
    print(f"총 소요 시간: {total_time:.1f}초")
    print(f"{'='*50}\n")

    if result.get("error"):
        return {
            "success": False,
            "error": result["error"],
        }

    return {
        "success": True,
        "metadata": result["metadata"],
        "summary": result["summary"],
        "keywords": result["keywords"],
        "transcript_chunks": result["transcript_chunks"],
        "concepts": result["concepts"],
        "key_moments": result["key_moments"],
        "summary_markdown": result["summary_markdown"],
    }
