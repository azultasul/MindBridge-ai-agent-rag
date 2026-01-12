"""Shared formatting utilities for summary outputs."""

import json
from typing import TypedDict, Optional


class Subtopic(TypedDict, total=False):
    id: str
    name: str
    key_points: list[str]
    code_snippet: Optional[dict]
    examples: Optional[list[str]]
    references: Optional[list[str]]


class ActionItem(TypedDict, total=False):
    task: str
    owner: str
    due: str
    priority: str


class TopicSummary(TypedDict, total=False):
    id: str
    topic: str
    key_points: list[str]
    conclusion: Optional[str]
    action_items: list[ActionItem]
    open_questions: list[str]
    subtopics: list[Subtopic]


class UnifiedSummary(TypedDict):
    title: str
    overall_summary: str
    keywords: list[str]
    summaries: list[TopicSummary]


def _parse_timestamp_to_seconds(timestamp: str) -> float:
    """타임스탬프 문자열을 초 단위로 변환합니다. (MM:SS 또는 HH:MM:SS)"""
    parts = timestamp.split(":")
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    elif len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    return 0.0


def transform_video_summary_to_unified(
    video_summary: dict,
    keywords: list[str],
    concepts: list[dict],
    video_title: str,
) -> UnifiedSummary:
    """영상 분석 결과를 통합 요약 형식으로 변환합니다.

    Args:
        video_summary: 영상 요약 정보 (one_line_summary, sections)
        keywords: 추출된 키워드 리스트
        concepts: 추출된 핵심 개념 리스트
        video_title: 영상 제목

    Returns:
        통합 요약 형식 (UnifiedSummary)
    """
    sections = video_summary.get("sections", [])

    # 각 section의 타임스탬프를 초 단위로 변환하여 범위 계산
    section_ranges = []
    for i, section in enumerate(sections):
        start_seconds = _parse_timestamp_to_seconds(section.get("timestamp", "00:00"))
        # 다음 섹션의 시작 시간까지가 현재 섹션의 범위
        if i + 1 < len(sections):
            end_seconds = _parse_timestamp_to_seconds(sections[i + 1].get("timestamp", "00:00"))
        else:
            end_seconds = float("inf")
        section_ranges.append((start_seconds, end_seconds))

    # concepts를 해당 섹션에 매핑
    section_concepts: dict[int, list[dict]] = {i: [] for i in range(len(sections))}
    for concept in concepts:
        concept_seconds = _parse_timestamp_to_seconds(concept.get("timestamp", "00:00"))
        for i, (start, end) in enumerate(section_ranges):
            if start <= concept_seconds < end:
                section_concepts[i].append(concept)
                break

    # summaries 생성
    summaries = []
    for i, section in enumerate(sections):
        topic_id = f"T{i + 1}"
        timestamp = section.get("timestamp", "00:00")
        title = section.get("title", "")
        points = section.get("points", [])

        # subtopics 생성 (concepts에서)
        subtopics = []
        for j, concept in enumerate(section_concepts.get(i, [])):
            subtopic_id = f"{topic_id}-S{j + 1}"
            term = concept.get("term", "")
            definition = concept.get("definition", "")
            context = concept.get("context", "")

            subtopic_points = []
            if definition:
                subtopic_points.append(definition)
            if context:
                subtopic_points.append(f"맥락: {context}")

            subtopics.append({
                "id": subtopic_id,
                "name": term,
                "key_points": subtopic_points,
            })

        summary_item: TopicSummary = {
            "id": topic_id,
            "topic": f"{title} ({timestamp})",
            "key_points": points,
            "subtopics": subtopics,
        }
        summaries.append(summary_item)

    return {
        "title": video_title,
        "overall_summary": video_summary.get("one_line_summary", ""),
        "keywords": keywords,
        "summaries": summaries,
    }


def _make_timestamp_link(text: str, video_id: str | None) -> str:
    """텍스트에서 타임스탬프를 찾아 YouTube 링크로 변환합니다.

    예: "제목 (01:30)" → "제목 ([01:30](https://youtu.be/VIDEO_ID?t=90))"
    """
    import re

    if not video_id:
        return text

    # (MM:SS) 또는 (HH:MM:SS) 패턴 찾기
    pattern = r'\((\d{1,2}:\d{2}(?::\d{2})?)\)'

    def replace_timestamp(match):
        timestamp = match.group(1)
        seconds = int(_parse_timestamp_to_seconds(timestamp))
        return f"([{timestamp}](https://youtu.be/{video_id}?t={seconds}))"

    return re.sub(pattern, replace_timestamp, text)


def format_summary_to_markdown(
    summary_json: str,
    include_keywords: bool = True,
    video_id: str | None = None,
) -> str:
    """요약 결과를 마크다운 형식으로 변환합니다.

    Args:
        summary_json: 주제별 요약 결과 (JSON 문자열)
        include_keywords: 핵심 키워드 섹션 포함 여부 (기본값: True, 노션 저장 시 True, 영상 요약 시 False)
        video_id: YouTube 영상 ID (타임스탬프 링크 생성용, 영상 요약 시 필요)

    Returns:
        마크다운 형식의 요약 문서

    마크다운 형식:
        # Title
        - overall summary (3-6 sentences)

        ## 핵심 키워드 (include_keywords=True일 때만)
        - keyword1
        - keyword2

        ## Major Topic (타임스탬프)
        - <요약> (key_points)
        - <결정/결론> (if present)
        - <Action Items> (task list format with metadata)
        - <Open Questions> (unresolved items)

        ### Subtopic
        - <이 파트에서 다루는 내용> (key_points)
        - <코드/스니펫> (code blocks)
        - <예시> (examples)
        - <참고 자료> (references)
    """
    try:
        data = json.loads(summary_json)
        lines = []

        # 제목
        title = data.get("title", "대화 요약")
        lines.append(f"# {title}")
        lines.append("")

        # 전체 요약
        if data.get("overall_summary"):
            lines.append(f"{data['overall_summary']}")
            lines.append("")

        # 핵심 키워드 (include_keywords=True일 때만 표시)
        if include_keywords and data.get("keywords"):
            lines.append("## 핵심 키워드")
            for keyword in data["keywords"]:
                lines.append(f"- {keyword}")
            lines.append("")

        for summary in data.get("summaries", []):
            topic_name = summary.get("topic", "")
            # 타임스탬프를 링크로 변환
            topic_with_link = _make_timestamp_link(topic_name, video_id)
            lines.append(f"## {topic_with_link}")
            lines.append("")

            # 핵심 포인트
            if summary.get("key_points"):
                for point in summary["key_points"]:
                    lines.append(f"- {point}")
                lines.append("")

            # 결론
            if summary.get("conclusion"):
                lines.append(f"- {summary['conclusion']}")
                lines.append("")

            # 액션 아이템
            if summary.get("action_items"):
                for action in summary["action_items"]:
                    if isinstance(action, dict):
                        task = action.get("task", "")
                        owner = action.get("owner", "unknown")
                        due = action.get("due", "TBD")
                        priority = action.get("priority", "medium")
                        priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(priority, "🟡")
                        lines.append(f"- [ ] {priority_emoji} {task} (owner: {owner}, due: {due})")
                    else:
                        lines.append(f"- [ ] {action}")
                lines.append("")

            # Open Questions
            if summary.get("open_questions"):
                for question in summary["open_questions"]:
                    lines.append(f"- {question}")
                lines.append("")

            # 소주제 (타임스탬프 링크 없이 제목만)
            for subtopic in summary.get("subtopics", []):
                sub_name = subtopic.get("name", "")
                lines.append(f"### {sub_name}")
                lines.append("")

                if subtopic.get("key_points"):
                    for point in subtopic["key_points"]:
                        lines.append(f"- {point}")
                    lines.append("")

                # 코드 스니펫 (객체 형태 지원)
                code_snippet = subtopic.get("code_snippet")
                if code_snippet:
                    if isinstance(code_snippet, dict):
                        lang = code_snippet.get("language", "")
                        code = code_snippet.get("code", "")
                        lines.append(f"```{lang}")
                        lines.append(code)
                        lines.append("```")
                    else:
                        lines.append("```")
                        lines.append(code_snippet)
                        lines.append("```")
                    lines.append("")

                # 예시
                if subtopic.get("examples"):
                    for example in subtopic["examples"]:
                        lines.append(f"- {example}")
                    lines.append("")

                # 참고 자료
                if subtopic.get("references"):
                    for ref in subtopic["references"]:
                        lines.append(f"- {ref}")
                    lines.append("")

        return "\n".join(lines)
    except json.JSONDecodeError as e:
        return f"# 오류\n\n요약 데이터 파싱 실패: {str(e)}"


__all__ = [
    "format_summary_to_markdown",
    "transform_video_summary_to_unified",
    "UnifiedSummary",
    "TopicSummary",
    "Subtopic",
    "ActionItem",
]
