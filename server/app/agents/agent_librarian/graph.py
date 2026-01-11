"""Agent Librarian LangGraph 정의.

4가지 액션을 수행하는 에이전트:
1. store_video - 영상 분석 결과를 벡터 DB에 저장
2. store_notion - 노션 문서를 벡터 DB에 저장
3. recommend - 영상 기반 관련 노션 문서 추천
4. search - 채팅용 컨텍스트 검색
"""

from functools import lru_cache
from typing import Literal, TypedDict, Any

from langgraph.graph import END, StateGraph

from app.agents.agent_librarian.tools import (
    video2db,
    notion2db,
    recommend_docs_3,
    search_contexts,
    get_stats,
    reset_db,
)


class LibrarianState(TypedDict):
    """Agent Librarian 상태."""

    # 입력
    action: Literal["store_video", "store_notion", "recommend", "search"]
    input_data: dict[str, Any]

    # 출력
    result: dict[str, Any] | None
    error: str | None


# ============================================================
# 노드 함수
# ============================================================

def route_action(state: LibrarianState) -> str:
    """액션에 따라 분기."""
    action = state.get("action", "")

    if action == "store_video":
        return "store_video"
    elif action == "store_notion":
        return "store_notion"
    elif action == "recommend":
        return "recommend"
    elif action == "search":
        return "search"
    else:
        return "error"


def store_video_node(state: LibrarianState) -> LibrarianState:
    """영상 분석 결과를 벡터 DB에 저장."""
    try:
        input_data = state.get("input_data", {})
        result = video2db(input_data)

        return {
            **state,
            "result": result,
            "error": result.get("error"),
        }
    except Exception as e:
        return {
            **state,
            "result": None,
            "error": str(e),
        }


def store_notion_node(state: LibrarianState) -> LibrarianState:
    """노션 문서를 벡터 DB에 저장."""
    try:
        input_data = state.get("input_data", {})
        result = notion2db(input_data)

        return {
            **state,
            "result": result,
            "error": result.get("error"),
        }
    except Exception as e:
        return {
            **state,
            "result": None,
            "error": str(e),
        }


def recommend_node(state: LibrarianState) -> LibrarianState:
    """영상 기반 관련 노션 문서 추천."""
    try:
        input_data = state.get("input_data", {})
        video_result = input_data.get("video_result", {})
        top_k = input_data.get("top_k", 3)

        result = recommend_docs_3(video_result, top_k=top_k)

        return {
            **state,
            "result": result,
            "error": result.get("error"),
        }
    except Exception as e:
        return {
            **state,
            "result": None,
            "error": str(e),
        }


def search_node(state: LibrarianState) -> LibrarianState:
    """채팅용 컨텍스트 검색."""
    try:
        input_data = state.get("input_data", {})
        query = input_data.get("query", "")
        video_id = input_data.get("video_id")
        top_k = input_data.get("top_k", 5)

        results = search_contexts(query=query, video_id=video_id, top_k=top_k)

        return {
            **state,
            "result": {"success": True, "results": results},
            "error": None,
        }
    except Exception as e:
        return {
            **state,
            "result": None,
            "error": str(e),
        }


def error_node(state: LibrarianState) -> LibrarianState:
    """잘못된 액션 처리."""
    return {
        **state,
        "result": None,
        "error": f"알 수 없는 액션: {state.get('action')}",
    }


# ============================================================
# 그래프 빌드
# ============================================================

def build_graph():
    """Agent Librarian 그래프를 빌드합니다."""
    workflow = StateGraph(LibrarianState)

    # 노드 추가
    workflow.add_node("store_video", store_video_node)
    workflow.add_node("store_notion", store_notion_node)
    workflow.add_node("recommend", recommend_node)
    workflow.add_node("search", search_node)
    workflow.add_node("error", error_node)

    # 시작점에서 액션에 따라 분기
    workflow.set_conditional_entry_point(
        route_action,
        {
            "store_video": "store_video",
            "store_notion": "store_notion",
            "recommend": "recommend",
            "search": "search",
            "error": "error",
        },
    )

    # 모든 노드 → END
    workflow.add_edge("store_video", END)
    workflow.add_edge("store_notion", END)
    workflow.add_edge("recommend", END)
    workflow.add_edge("search", END)
    workflow.add_edge("error", END)

    return workflow.compile()


@lru_cache(maxsize=1)
def get_graph():
    """컴파일된 그래프를 반환합니다 (캐싱)."""
    return build_graph()


# ============================================================
# 실행 함수
# ============================================================

def run_librarian(
    action: Literal["store_video", "store_notion", "recommend", "search"],
    input_data: dict[str, Any],
) -> dict[str, Any]:
    """Agent Librarian을 실행합니다.

    Args:
        action: 수행할 액션
            - "store_video": 영상 분석 결과 저장
            - "store_notion": 노션 문서 저장
            - "recommend": 관련 문서 추천
            - "search": 채팅용 검색
        input_data: 액션별 입력 데이터

    Returns:
        실행 결과
    """
    graph = get_graph()

    initial_state: LibrarianState = {
        "action": action,
        "input_data": input_data,
        "result": None,
        "error": None,
    }

    final_state = graph.invoke(initial_state)

    return {
        "success": final_state.get("error") is None,
        "result": final_state.get("result"),
        "error": final_state.get("error"),
    }


# ============================================================
# 편의 함수 (기존 tools.py 인터페이스 유지)
# ============================================================

def librarian_store_video(video_analysis_result: dict) -> dict:
    """영상 분석 결과를 벡터 DB에 저장합니다."""
    return run_librarian("store_video", video_analysis_result)


def librarian_store_notion(notion_sync_result: dict) -> dict:
    """노션 문서를 벡터 DB에 저장합니다."""
    return run_librarian("store_notion", notion_sync_result)


def librarian_recommend(video_result: dict, top_k: int = 3) -> dict:
    """영상 기반 관련 노션 문서를 추천합니다."""
    return run_librarian("recommend", {"video_result": video_result, "top_k": top_k})


def librarian_search(query: str, video_id: str = None, top_k: int = 5) -> dict:
    """채팅용 컨텍스트를 검색합니다."""
    return run_librarian("search", {"query": query, "video_id": video_id, "top_k": top_k})
