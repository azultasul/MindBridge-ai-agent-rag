"""Chatbot 에이전트 LangGraph 정의."""

import operator
from functools import lru_cache
from typing import Annotated, AsyncIterator, Sequence, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.core.config import settings
from app.agents.chatbot.prompts import (
    SYSTEM_PROMPT,
    RELATED_DOCS_TEMPLATE,
    NO_CONTEXT_SYSTEM_PROMPT,
)
from app.agents.agent_librarian.tools import recommend_docs
from app.services.vector_store import VectorStore


class ChatState(TypedDict):
    """Chatbot 상태."""

    # 컨텍스트 (영상 정보)
    video_id: str
    video_title: str
    video_channel: str
    video_summary: str
    transcript: str  # deprecated, RAG로 대체되지만 하위 호환성 유지

    # Notion 문서 (feature 기반)
    related_docs: list[dict]

    # 대화 기록
    messages: Annotated[Sequence[BaseMessage], operator.add]


def get_llm(streaming: bool = False) -> ChatOpenAI:
    """LLM 인스턴스를 반환합니다."""
    return ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.7,
        api_key=settings.OPENAI_API_KEY,
        streaming=streaming,
    )


def get_recommended_docs(video_id: str) -> list[dict]:
    """video_id 기반으로 추천 노션 문서를 가져옵니다."""
    try:
        vector_store = VectorStore()
        video_info = vector_store.get_video_info(video_id)

        if not video_info:
            print(f"[Chatbot] 영상 정보 없음: video_id={video_id}")
            return []

        print(f"[Chatbot] 영상 정보 조회됨: keywords={video_info.get('keywords', [])}, chunks={len(video_info.get('transcript_chunks', []))}개")

        rec_result = recommend_docs(video_info)
        print(f"[Chatbot] recommend_docs 결과: success={rec_result.get('success')}, 추천={len(rec_result.get('recommendations', []))}개")

        if not rec_result.get("success"):
            print(f"[Chatbot] recommend_docs 실패: {rec_result.get('error')}")
            return []

        return rec_result.get("recommendations", [])
    except Exception as e:
        print(f"[Chatbot] 추천 문서 가져오기 실패: {e}")
        import traceback
        traceback.print_exc()
        return []


def search_relevant_segments(
    query: str,
    video_id: str,
    top_k: int = 5,
) -> list[dict]:
    """사용자 질문에 관련된 자막 세그먼트를 검색합니다 (Bi-Encoder + Cross-Encoder).

    Args:
        query: 사용자 질문
        video_id: YouTube 영상 ID
        top_k: 반환할 결과 개수

    Returns:
        검색 결과 리스트 (텍스트, 타임스탬프, 링크 포함)
    """
    from app.agents.agent_librarian.tools import search_contexts
    from app.services.youtube import format_timestamp

    print(f"\n[RAG Search] Called with query='{query}', video_id='{video_id}' (Cross-Encoder enabled)")

    try:
        # RAG 파이프라인: Bi-Encoder 검색 → Cross-Encoder 리랭킹
        results = search_contexts(
            query=query,
            video_id=video_id,
            top_k=top_k,
        )

        # 결과 형식 변환 (기존 인터페이스 유지)
        formatted_results = []
        for item in results:
            metadata = item.get("metadata", {})
            source_type = item.get("source_type", "video")
            start_time = metadata.get("start", 0.0)
            if source_type == "video":
                print(
                    "[RAG Search] meta",
                    {
                        "start": start_time,
                        "formatted_timestamp": metadata.get("formatted_timestamp"),
                        "timestamp_link": metadata.get("timestamp_link"),
                        "video_id": metadata.get("video_id"),
                        "segment_id": metadata.get("segment_id"),
                    },
                )

            formatted_result = {
                "text": item.get("document", ""),
                "score": float(item.get("rerank_score", item.get("score", 0))),
                "timestamp": metadata.get("formatted_timestamp", format_timestamp(start_time)),
                "timestamp_link": metadata.get("timestamp_link", f"https://youtu.be/{metadata.get('video_id', '')}?t={int(start_time)}"),
                "start": start_time,
                "video_title": metadata.get("video_title", ""),
                "video_channel": metadata.get("video_channel", ""),
                "source_type": source_type,
            }

            # 노션 문서인 경우 추가 정보
            if source_type == "notion":
                formatted_result["ndoc_title"] = metadata.get("ndoc_title", "")
                formatted_result["ndoc_url"] = metadata.get("url", "")

            formatted_results.append(formatted_result)

        print(f"[RAG Search] Found {len(formatted_results)} results (reranked)")
        if formatted_results:
            for i, r in enumerate(formatted_results[:3]):
                source = f"[{r['source_type']}]" if r.get('source_type') else ""
                timestamp = r.get('timestamp', 'N/A')
                print(f"  Result {i+1}: {source} [{timestamp}] {r['text'][:80]}...")
        else:
            print(f"[RAG Search] WARNING: No results found!")

        return formatted_results
    except Exception as e:
        print(f"[RAG Search] ERROR: {e}")
        import traceback
        traceback.print_exc()
        return []


def format_search_results(segments: list[dict]) -> str:
    """RAG 검색 결과를 텍스트로 포맷합니다 (영상 + 노션 구분)."""
    if not segments:
        return ""

    video_results = []
    notion_results = []

    for seg in segments:
        source_type = seg.get("source_type", "video")

        if source_type == "notion":
            # 노션 문서
            title = seg.get("ndoc_title", "Notion 문서")
            url = seg.get("ndoc_url", "")
            text = seg.get("text", "")
            if url:
                notion_results.append(f"**[{title}]({url})**\n{text}")
            else:
                notion_results.append(f"**{title}**\n{text}")
        else:
            # 영상 자막
            timestamp = seg.get("timestamp", "00:00")
            link = seg.get("timestamp_link", "")
            text = seg.get("text", "")
            video_results.append(f"[{timestamp}]({link}) {text}")

    result_parts = []

    if video_results:
        result_parts.append("### 영상 관련 구간\n" + "\n\n".join(video_results))

    if notion_results:
        result_parts.append("### 관련 노션 문서\n" + "\n\n".join(notion_results))

    return "\n\n".join(result_parts)


def build_system_message(state: ChatState, related_segments: str = "") -> str:
    """컨텍스트를 기반으로 시스템 메시지를 생성합니다."""
    # 영상 컨텍스트가 없는 경우
    if not state.get("video_title"):
        return NO_CONTEXT_SYSTEM_PROMPT

    # 관련 문서 섹션 생성 (Notion 문서)
    related_docs_section = ""
    if state.get("related_docs"):
        docs_parts = []
        for doc in state["related_docs"]:
            # recommend_docs 형식(ndoc_title) 또는 기존 형식(title) 둘 다 지원
            doc_title = doc.get("ndoc_title") or doc.get("title", "Untitled")
            doc_url = doc.get("url", "")

            # content_blocks가 있으면 구조화된 정보 제공
            content_blocks = doc.get("content_blocks", [])
            if content_blocks:
                # 섹션별로 그룹화
                sections = {}
                for block in content_blocks:
                    section = block.get("section") or "기타"
                    if section not in sections:
                        sections[section] = []
                    # 주요 블록만 포함 (헤딩 제외, 텍스트 길이 제한)
                    if block.get("type") not in ["heading_1", "heading_2", "heading_3"]:
                        text = block.get("text", "")[:200]  # 텍스트 길이 제한
                        if text:
                            sections[section].append({
                                "text": text,
                                "url": block.get("url", "")
                            })

                # 문서 정보 생성
                doc_info = f"\n### [{doc_title}]({doc_url})\n"
                for section_name, blocks in list(sections.items())[:5]:  # 최대 5개 섹션
                    doc_info += f"\n#### {section_name}\n"
                    for block in blocks[:3]:  # 섹션당 최대 3개 블록
                        doc_info += f"- {block['text']}\n"
                        doc_info += f"  (출처: {block['url']})\n"

                docs_parts.append(doc_info)
            else:
                # content_blocks가 없으면 기존 content 사용, 없으면 제목/URL만
                content = doc.get("content", "")[:1000]
                if content:
                    doc_info = f"\n### [{doc_title}]({doc_url})\n{content}\n"
                else:
                    doc_info = f"\n- [{doc_title}]({doc_url})\n"
                docs_parts.append(doc_info)

        print(f"[Chatbot] docs_parts 개수: {len(docs_parts)}")
        for i, part in enumerate(docs_parts):
            print(f"[Chatbot] docs_parts[{i}]: {part[:100]}...")

        if docs_parts:
            docs_text = "\n".join(docs_parts)
            related_docs_section = RELATED_DOCS_TEMPLATE.format(docs=docs_text)
            print(f"[Chatbot] related_docs_section 생성됨 (길이: {len(related_docs_section)})")

    return SYSTEM_PROMPT.format(
        video_id=state.get("video_id", ""),
        video_title=state.get("video_title", ""),
        video_channel=state.get("video_channel", ""),
        video_summary=state.get("video_summary", "요약 정보 없음"),
        related_segments=related_segments if related_segments else "검색 결과 없음",
        related_docs_section=related_docs_section,
    )


def chat_node(state: ChatState) -> dict:
    """채팅 노드: 사용자 메시지에 응답합니다."""
    llm = get_llm(streaming=False)

    system_message = build_system_message(state)
    messages = [SystemMessage(content=system_message)] + list(state["messages"])

    response = llm.invoke(messages)

    return {"messages": [response]}


@lru_cache(maxsize=1)
def get_graph():
    """컴파일된 그래프를 반환합니다 (캐싱).

    Note: Chatbot은 단순 구조이므로 StateGraph 대신 직접 함수 호출을 사용합니다.
    """
    # 단순 채팅은 그래프 없이 직접 처리
    return None


def run_chatbot(
    message: str,
    video_context: dict | None = None,
    chat_history: list[dict] | None = None,
) -> str:
    """Chatbot을 실행합니다 (동기 버전).

    Args:
        message: 사용자 메시지
        video_context: 영상 컨텍스트 (video_id, video_title, video_channel, video_summary, related_docs)
        chat_history: 이전 대화 기록 [{"role": "user"|"assistant", "content": "..."}]

    Returns:
        AI 응답 텍스트
    """
    video_id = video_context.get("video_id", "") if video_context else ""

    # "관련 노션 문서" 키워드 감지 시 바로 추천 문서 반환
    if "관련" in message and "노션" in message and "문서" in message:
        print(f"[Chatbot] 관련 노션 문서 요청 감지: video_id={video_id}")
        if video_id:
            recommendations = get_recommended_docs(video_id)
            if recommendations:
                result = "📚 연관된 Notion 문서\n\n"
                for doc in recommendations:
                    title = doc.get("ndoc_title") or doc.get("title", "Untitled")
                    url = doc.get("url", "")
                    result += f"- {title} ({url})\n"
                return result
            else:
                return "현재 영상과 연관된 Notion 문서가 없습니다."
        else:
            return "영상을 먼저 분석해주세요."

    llm = get_llm(streaming=False)

    # 추천 문서 자동 가져오기
    related_docs = video_context.get("related_docs", []) if video_context else []
    if not related_docs and video_id:
        print(f"[Chatbot] 추천 문서 자동 조회: video_id={video_id}")
        related_docs = get_recommended_docs(video_id)
        print(f"[Chatbot] 추천 문서 {len(related_docs)}개 조회됨")

    state: ChatState = {
        "video_id": video_id,
        "video_title": video_context.get("video_title", "") if video_context else "",
        "video_channel": video_context.get("video_channel", "") if video_context else "",
        "video_summary": video_context.get("video_summary", "") if video_context else "",
        "transcript": "",  # deprecated, RAG로 대체
        "related_docs": related_docs,
        "messages": [],
    }

    # RAG 검색: 관련 자막 세그먼트 찾기
    related_segments_text = ""
    if state["video_id"]:
        print(f"\n[Chatbot] Starting RAG search for video_id: {state['video_id']}")
        segments = search_relevant_segments(
            query=message,
            video_id=state["video_id"],
            top_k=5,
        )

        if segments:
            related_segments_text = format_search_results(segments)
            print(f"[Chatbot] Created context with {len(segments)} segments (video + notion)")
        else:
            print(f"[Chatbot] WARNING: No segments found for query!")
    else:
        print(f"[Chatbot] WARNING: No video_id provided!")

    # 시스템 메시지 생성 (RAG 결과 포함)
    system_message = build_system_message(state, related_segments_text)
    messages = [SystemMessage(content=system_message)]

    # 대화 기록 추가
    if chat_history:
        for msg in chat_history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))

    # 현재 메시지 추가
    messages.append(HumanMessage(content=message))

    # LLM 호출
    response = llm.invoke(messages)

    return response.content


async def stream_chatbot(
    message: str,
    video_context: dict | None = None,
    chat_history: list[dict] | None = None,
) -> AsyncIterator[str]:
    """Chatbot을 실행합니다 (스트리밍 버전).

    Args:
        message: 사용자 메시지
        video_context: 영상 컨텍스트 (video_id, video_title, video_channel, video_summary, related_docs)
        chat_history: 이전 대화 기록

    Yields:
        AI 응답 텍스트 청크
    """
    video_id = video_context.get("video_id", "") if video_context else ""

    # "관련 노션 문서" 키워드 감지 시 바로 추천 문서 반환
    if "관련" in message and "노션" in message and "문서" in message:
        print(f"[Chatbot] 관련 노션 문서 요청 감지: video_id={video_id}")
        if video_id:
            recommendations = get_recommended_docs(video_id)
            if recommendations:
                result = "📚 연관된 Notion 문서\n\n"
                for doc in recommendations:
                    title = doc.get("ndoc_title") or doc.get("title", "Untitled")
                    url = doc.get("url", "")
                    result += f"- {title} ({url})\n"
                yield result
                return
            else:
                yield "현재 영상과 연관된 Notion 문서가 없습니다."
                return
        else:
            yield "영상을 먼저 분석해주세요."
            return

    llm = get_llm(streaming=True)

    # 추천 문서 자동 가져오기
    related_docs = video_context.get("related_docs", []) if video_context else []
    if not related_docs and video_id:
        print(f"[Chatbot] 추천 문서 자동 조회: video_id={video_id}")
        related_docs = get_recommended_docs(video_id)
        print(f"[Chatbot] 추천 문서 {len(related_docs)}개 조회됨")

    state: ChatState = {
        "video_id": video_id,
        "video_title": video_context.get("video_title", "") if video_context else "",
        "video_channel": video_context.get("video_channel", "") if video_context else "",
        "video_summary": video_context.get("video_summary", "") if video_context else "",
        "transcript": "",  # deprecated, RAG로 대체
        "related_docs": related_docs,
        "messages": [],
    }

    # RAG 검색: 관련 자막 세그먼트 찾기
    related_segments_text = ""
    if state["video_id"]:
        print(f"\n[Chatbot] Starting RAG search for video_id: {state['video_id']}")
        segments = search_relevant_segments(
            query=message,
            video_id=state["video_id"],
            top_k=5,
        )

        if segments:
            related_segments_text = format_search_results(segments)
            print(f"[Chatbot] Created context with {len(segments)} segments (video + notion)")
        else:
            print(f"[Chatbot] WARNING: No segments found for query!")
    else:
        print(f"[Chatbot] WARNING: No video_id provided!")

    # 시스템 메시지 생성 (RAG 결과 포함)
    system_message = build_system_message(state, related_segments_text)
    messages = [SystemMessage(content=system_message)]

    # 대화 기록 추가
    if chat_history:
        for msg in chat_history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))

    # 현재 메시지 추가
    messages.append(HumanMessage(content=message))

    # LLM 스트리밍 호출
    async for chunk in llm.astream(messages):
        if chunk.content:
            yield chunk.content
