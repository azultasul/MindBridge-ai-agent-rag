"""Video Analyst 에이전트 LangGraph 정의."""

import json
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
from app.agents.video_analyst.tools import (
    generate_summary,
    extract_keywords,
    extract_concepts,
    detect_key_moments,
)


class VideoAnalystState(TypedDict):
    """Video Analyst 에이전트 상태."""

    # 입력
    video_url: str

    # 중간 상태
    video_id: str
    error: str | None

    # 출력
    metadata: dict | None
    transcript_chunks: list[dict]
    full_transcript: str
    summary: dict | None
    keywords: list[str]
    concepts: list[dict]  # 핵심 개념 리스트
    key_moments: list[dict]  # 핵심 순간 리스트


def validate_url(state: VideoAnalystState) -> VideoAnalystState:
    """YouTube URL을 검증하고 video_id를 추출합니다."""
    video_id = extract_video_id(state["video_url"])

    if not video_id:
        return {
            **state,
            "error": "유효하지 않은 YouTube URL입니다.",
        }

    return {
        **state,
        "video_id": video_id,
        "error": None,
    }


def fetch_metadata(state: VideoAnalystState) -> VideoAnalystState:
    """영상 메타데이터를 가져옵니다."""
    if state.get("error"):
        return state

    try:
        metadata = get_video_metadata(state["video_id"])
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

    try:
        segments = get_transcript(state["video_id"])
        chunks = chunk_transcript(segments)

        # 전체 자막 텍스트 생성
        full_transcript = ""
        for chunk in chunks:
            timestamp = format_timestamp(chunk["start"])
            full_transcript += f"\n[{timestamp}]\n{chunk['text']}\n"

        return {
            **state,
            "transcript_chunks": chunks,
            "full_transcript": full_transcript.strip(),
        }
    except Exception as e:
        return {
            **state,
            "error": f"자막 가져오기 실패: {e}",
        }


def analyze_content(state: VideoAnalystState) -> VideoAnalystState:
    """영상 내용을 분석하여 요약과 키워드를 추출합니다."""
    if state.get("error"):
        return state

    metadata = state["metadata"]
    transcript = state["full_transcript"]

    try:
        # 요약 생성
        summary = generate_summary(
            title=metadata["title"],
            channel=metadata["channel"],
            duration=metadata["duration"],
            transcript=transcript,
        )

        # 키워드 추출
        one_line_summary = summary.get("one_line_summary", "")
        keywords = extract_keywords(
            title=metadata["title"],
            channel=metadata["channel"],
            summary=one_line_summary,
        )

        return {
            **state,
            "summary": summary,
            "keywords": keywords,
        }
    except Exception as e:
        return {
            **state,
            "error": f"분석 실패: {e}",
        }


def extract_concepts_node(state: VideoAnalystState) -> VideoAnalystState:
    """영상에서 핵심 개념을 추출합니다."""
    if state.get("error"):
        return state

    metadata = state["metadata"]
    transcript = state["full_transcript"]

    try:
        concepts = extract_concepts(
            title=metadata["title"],
            channel=metadata["channel"],
            duration=metadata["duration"],
            transcript=transcript,
        )

        return {
            **state,
            "concepts": concepts,
        }
    except Exception as e:
        # 개념 추출 실패 시에도 계속 진행 (선택적 기능)
        return {
            **state,
            "concepts": [],
        }


def detect_key_moments_node(state: VideoAnalystState) -> VideoAnalystState:
    """영상에서 핵심 순간을 감지합니다."""
    if state.get("error"):
        return state

    metadata = state["metadata"]
    transcript = state["full_transcript"]

    try:
        key_moments = detect_key_moments(
            title=metadata["title"],
            channel=metadata["channel"],
            duration=metadata["duration"],
            transcript=transcript,
        )

        return {
            **state,
            "key_moments": key_moments,
        }
    except Exception as e:
        # 핵심 순간 감지 실패 시에도 계속 진행 (선택적 기능)
        return {
            **state,
            "key_moments": [],
        }


def store_vectors_node(state: VideoAnalystState) -> VideoAnalystState:
    """자막을 벡터 DB에 저장합니다 (선택적 기능)."""
    if state.get("error"):
        return state

    try:
        from app.services.vector_store import TranscriptVectorStore

        vector_store = TranscriptVectorStore()

        # 자막 세그먼트 가져오기
        segments = get_transcript(state["video_id"])

        # 메타데이터
        metadata = state["metadata"]

        # 벡터화 및 저장
        count = vector_store.add_video_transcript(
            video_id=state["video_id"],
            segments=segments,
            metadata=metadata,
        )

        print(f"[Vector Store] {count}개 청크 저장 완료")

    except Exception as e:
        # 벡터 저장 실패해도 계속 진행 (선택적 기능)
        print(f"[Vector Store] 저장 실패 (무시): {e}")

    return state


def should_continue(state: VideoAnalystState) -> str:
    """에러 발생 시 종료, 아니면 계속 진행."""
    if state.get("error"):
        return "end"
    return "continue"


def build_graph():
    """Video Analyst 그래프를 빌드합니다."""
    workflow = StateGraph(VideoAnalystState)

    # 노드 추가
    workflow.add_node("validate_url", validate_url)
    workflow.add_node("fetch_metadata", fetch_metadata)
    workflow.add_node("fetch_transcript", fetch_transcript)
    workflow.add_node("analyze_content", analyze_content)
    workflow.add_node("extract_concepts", extract_concepts_node)
    workflow.add_node("detect_key_moments", detect_key_moments_node)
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
        {"continue": "extract_concepts", "end": END},
    )

    workflow.add_edge("extract_concepts", "detect_key_moments")
    workflow.add_edge("detect_key_moments", "store_vectors")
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
    graph = get_graph()

    initial_state: VideoAnalystState = {
        "video_url": video_url,
        "video_id": "",
        "error": None,
        "metadata": None,
        "transcript_chunks": [],
        "full_transcript": "",
        "summary": None,
        "keywords": [],
        "concepts": [],
        "key_moments": [],
    }

    result = graph.invoke(initial_state)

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
    }
