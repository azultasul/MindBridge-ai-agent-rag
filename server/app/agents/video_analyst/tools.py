"""Video Analyst 에이전트 도구."""

import json
import re

from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

from app.core.config import settings
from app.services.youtube import (
    extract_video_id,
    get_transcript,
    get_video_metadata,
    chunk_transcript,
    format_timestamp,
)
from app.agents.video_analyst.prompts import (
    SUMMARY_SYSTEM_PROMPT,
    SUMMARY_USER_PROMPT,
    KEYWORD_SYSTEM_PROMPT,
    KEYWORD_USER_PROMPT,
    CONCEPT_EXTRACTION_SYSTEM_PROMPT,
    CONCEPT_EXTRACTION_USER_PROMPT,
    KEY_MOMENTS_SYSTEM_PROMPT,
    KEY_MOMENTS_USER_PROMPT,
    COMBINED_ANALYSIS_SYSTEM_PROMPT,
    COMBINED_ANALYSIS_USER_PROMPT,
)


def get_llm():
    """LLM 인스턴스를 반환합니다."""
    return ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        api_key=settings.OPENAI_API_KEY,
    )


def extract_json_from_response(text: str) -> dict:
    """LLM 응답에서 JSON을 추출합니다."""
    # 코드 블록에서 JSON 추출 시도
    json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if json_match:
        try:
            return json.loads(json_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 전체 텍스트에서 JSON 추출 시도
    try:
        # { 로 시작하는 부분 찾기
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end > start:
            return json.loads(text[start:end])
    except json.JSONDecodeError:
        pass

    raise ValueError(f"JSON 파싱 실패: {text[:200]}")


@tool
def fetch_video_info(url: str) -> str:
    """YouTube URL에서 영상 정보와 자막을 가져옵니다.

    Args:
        url: YouTube 영상 URL

    Returns:
        영상 메타데이터와 자막 정보를 담은 JSON 문자열
    """
    video_id = extract_video_id(url)
    if not video_id:
        return json.dumps({"error": "유효하지 않은 YouTube URL입니다."}, ensure_ascii=False)

    try:
        # 메타데이터 가져오기
        metadata = get_video_metadata(video_id)

        # 자막 가져오기
        segments = get_transcript(video_id)

        # 자막 청킹
        chunks = chunk_transcript(segments)

        # 전체 자막 텍스트 생성
        full_transcript = ""
        for chunk in chunks:
            timestamp = format_timestamp(chunk["start"])
            full_transcript += f"\n[{timestamp}]\n{chunk['text']}\n"

        return json.dumps(
            {
                "metadata": metadata.to_dict(),
                "transcript_chunks": chunks,
                "full_transcript": full_transcript.strip(),
            },
            ensure_ascii=False,
        )

    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


def generate_summary(
    title: str,
    channel: str,
    duration: int,
    transcript: str,
) -> dict:
    """영상 자막을 분석하여 구조화된 요약을 생성합니다.

    Args:
        title: 영상 제목
        channel: 채널명
        duration: 영상 길이 (초)
        transcript: 자막 텍스트

    Returns:
        요약 정보 딕셔너리
    """
    llm = get_llm()

    # 영상 길이 포맷팅
    duration_str = format_timestamp(duration)

    user_message = SUMMARY_USER_PROMPT.format(
        title=title,
        channel=channel,
        duration=duration_str,
        transcript=transcript[:15000],  # 토큰 제한
    )

    response = llm.invoke([
        {"role": "system", "content": SUMMARY_SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ])

    return extract_json_from_response(response.content)


def extract_keywords(
    title: str,
    channel: str,
    summary: str,
) -> list[str]:
    """영상 정보에서 핵심 키워드를 추출합니다.

    Args:
        title: 영상 제목
        channel: 채널명
        summary: 영상 요약

    Returns:
        키워드 리스트
    """
    llm = get_llm()

    user_message = KEYWORD_USER_PROMPT.format(
        title=title,
        channel=channel,
        summary=summary,
    )

    response = llm.invoke([
        {"role": "system", "content": KEYWORD_SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ])

    result = extract_json_from_response(response.content)
    return result.get("keywords", [])


def extract_concepts(
    title: str,
    channel: str,
    duration: int,
    transcript: str,
) -> list[dict]:
    """영상에서 핵심 개념과 용어를 추출합니다.

    Args:
        title: 영상 제목
        channel: 채널명
        duration: 영상 길이 (초)
        transcript: 자막 텍스트

    Returns:
        개념 리스트 (term, definition, timestamp, context)
    """
    llm = get_llm()

    duration_str = format_timestamp(duration)

    user_message = CONCEPT_EXTRACTION_USER_PROMPT.format(
        title=title,
        channel=channel,
        duration=duration_str,
        transcript=transcript[:15000],  # 토큰 제한
    )

    response = llm.invoke([
        {"role": "system", "content": CONCEPT_EXTRACTION_SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ])

    result = extract_json_from_response(response.content)
    return result.get("concepts", [])


def detect_key_moments(
    title: str,
    channel: str,
    duration: int,
    transcript: str,
) -> list[dict]:
    """영상에서 핵심 순간을 감지합니다.

    Args:
        title: 영상 제목
        channel: 채널명
        duration: 영상 길이 (초)
        transcript: 자막 텍스트

    Returns:
        핵심 순간 리스트 (timestamp, type, description, importance)
    """
    llm = get_llm()

    duration_str = format_timestamp(duration)

    user_message = KEY_MOMENTS_USER_PROMPT.format(
        title=title,
        channel=channel,
        duration=duration_str,
        transcript=transcript[:15000],  # 토큰 제한
    )

    response = llm.invoke([
        {"role": "system", "content": KEY_MOMENTS_SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ])

    result = extract_json_from_response(response.content)
    return result.get("key_moments", [])


def analyze_video_combined(
    title: str,
    channel: str,
    duration: int,
    transcript: str,
) -> dict:
    """영상을 한 번에 분석합니다 (요약 + 키워드 + 개념 + 핵심순간).

    Args:
        title: 영상 제목
        channel: 채널명
        duration: 영상 길이 (초)
        transcript: 자막 텍스트

    Returns:
        통합 분석 결과 딕셔너리
    """
    llm = get_llm()

    duration_str = format_timestamp(duration)

    user_message = COMBINED_ANALYSIS_USER_PROMPT.format(
        title=title,
        channel=channel,
        duration=duration_str,
        transcript=transcript[:15000],  # 토큰 제한
    )

    response = llm.invoke([
        {"role": "system", "content": COMBINED_ANALYSIS_SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ])

    result = extract_json_from_response(response.content)

    # 결과 검증 및 기본값 설정
    return {
        "summary": result.get("summary", {"one_line_summary": "", "sections": []}),
        "keywords": result.get("keywords", []),
        "concepts": result.get("concepts", []),
        "key_moments": result.get("key_moments", []),
    }


# LangGraph에서 사용할 도구 리스트
langchain_tools = [fetch_video_info]
