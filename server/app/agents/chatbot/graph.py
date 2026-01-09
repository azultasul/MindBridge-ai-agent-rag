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


class ChatState(TypedDict):
    """Chatbot 상태."""

    # 컨텍스트 (영상 정보)
    video_title: str
    video_channel: str
    video_summary: str
    transcript: str
    related_docs: list[dict]  # RAG 결과 (선택적)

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


def build_system_message(state: ChatState) -> str:
    """컨텍스트를 기반으로 시스템 메시지를 생성합니다."""
    # 영상 컨텍스트가 없는 경우
    if not state.get("video_title"):
        return NO_CONTEXT_SYSTEM_PROMPT

    # 관련 문서 섹션 생성
    related_docs_section = ""
    if state.get("related_docs"):
        docs_parts = []
        for doc in state["related_docs"]:
            doc_title = doc.get("title", "Untitled")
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
                # content_blocks가 없으면 기존 content 사용
                content = doc.get("content", "")[:1000]  # 전체 텍스트 제한
                if content:
                    doc_info = f"\n### [{doc_title}]({doc_url})\n{content}\n"
                    docs_parts.append(doc_info)

        if docs_parts:
            docs_text = "\n".join(docs_parts)
            related_docs_section = RELATED_DOCS_TEMPLATE.format(docs=docs_text)

    return SYSTEM_PROMPT.format(
        video_title=state.get("video_title", ""),
        video_channel=state.get("video_channel", ""),
        video_summary=state.get("video_summary", "요약 정보 없음"),
        transcript=state.get("transcript", "자막 정보 없음")[:8000],  # 토큰 제한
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
        video_context: 영상 컨텍스트 (video_title, video_channel, video_summary, transcript)
        chat_history: 이전 대화 기록 [{"role": "user"|"assistant", "content": "..."}]

    Returns:
        AI 응답 텍스트
    """
    llm = get_llm(streaming=False)

    # 상태 구성
    state: ChatState = {
        "video_title": video_context.get("video_title", "") if video_context else "",
        "video_channel": video_context.get("video_channel", "") if video_context else "",
        "video_summary": video_context.get("video_summary", "") if video_context else "",
        "transcript": video_context.get("transcript", "") if video_context else "",
        "related_docs": video_context.get("related_docs", []) if video_context else [],
        "messages": [],
    }

    # 시스템 메시지 생성
    system_message = build_system_message(state)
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
        video_context: 영상 컨텍스트
        chat_history: 이전 대화 기록

    Yields:
        AI 응답 텍스트 청크
    """
    llm = get_llm(streaming=True)

    # 상태 구성
    state: ChatState = {
        "video_title": video_context.get("video_title", "") if video_context else "",
        "video_channel": video_context.get("video_channel", "") if video_context else "",
        "video_summary": video_context.get("video_summary", "") if video_context else "",
        "transcript": video_context.get("transcript", "") if video_context else "",
        "related_docs": video_context.get("related_docs", []) if video_context else [],
        "messages": [],
    }

    # 시스템 메시지 생성
    system_message = build_system_message(state)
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
