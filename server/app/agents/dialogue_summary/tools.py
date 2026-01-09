import json
from typing import List

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

from app.core.config import settings


llm = ChatOpenAI(
    model="gpt-4.1-nano",
    temperature=0,
    api_key=settings.OPENAI_API_KEY,
)


@tool
def extract_topics_tool(conversation: str) -> str:
    """대화 내용에서 논의된 주요 주제와 소주제를 추출합니다.

    Args:
        conversation: 사용자와 챗봇의 대화 내용 (문자열)

    Returns:
        추출된 주제 목록 (JSON 형식, 대주제와 소주제 포함)
    """
    prompt = f"""
다음 대화에서 논의된 주요 주제(대주제)와 소주제를 추출해주세요.

규칙:
1. 대주제는 대화의 큰 흐름을 나타내는 주제입니다.
2. 소주제는 대주제 안에서 구체적으로 논의된 세부 주제입니다.
3. 소주제가 없는 대주제는 subtopics를 빈 배열로 두세요.
4. 각 주제는 명확하고 간결하게 작성해주세요.

대화 내용:
{conversation}

출력 형식 (JSON):
{{
    "topics": [
        {{
            "id": "T1",
            "name": "대주제명",
            "subtopics": [
                {{"id": "T1-S1", "name": "소주제명"}},
                {{"id": "T1-S2", "name": "소주제명"}}
            ]
        }},
        {{
            "id": "T2",
            "name": "대주제명",
            "subtopics": []
        }}
    ]
}}
"""
    try:
        response = llm.invoke(prompt)
        content = response.content.strip()
        # JSON 파싱 시도
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        return content
    except Exception as e:
        return json.dumps({"error": f"주제 추출 실패: {str(e)}"}, ensure_ascii=False)


@tool
def summarize_dialogue_tool(conversation: str, topics: str) -> str:
    """주제별로 대화 내용을 요약합니다 (대주제/소주제 구조).

    Args:
        conversation: 사용자와 챗봇의 대화 내용
        topics: 추출된 주제 목록 (JSON 문자열, 대주제/소주제 포함)

    Returns:
        주제별 요약 결과 (JSON 형식)
    """
    prompt = f"""
당신은 대화 요약 전문가입니다. 다음 대화를 대주제와 소주제 구조에 맞춰 체계적으로 요약해주세요.

## 입력 정보

### 추출된 주제 목록:
{topics}

### 대화 내용:
{conversation}

## 요약 규칙

### 대주제(Major Topic) 요약 규칙:
1. 각 대주제의 핵심 내용을 3-6개의 bullet point로 정리
2. 대화에서 명확한 결론/합의가 있으면 conclusion에 기록 (없으면 null)
3. 해야 할 일이 언급되었으면 action_items에 체크리스트 형태로 기록
4. 아직 해결되지 않은 질문이 있으면 open_questions에 기록

### 소주제(Subtopic) 요약 규칙:
1. 소주제별로 구체적인 핵심 포인트 2-4개 정리
2. 코드, 명령어, 설정값 등 기술적 내용이 있으면 code_snippet에 기록
3. 예시나 구체적인 사례가 있으면 examples에 기록
4. 참고 링크나 문서가 언급되었으면 references에 기록

### 마크다운 활용 가이드:
- **bullet point**: 핵심 내용 나열에 사용
- **code block**: 코드, 명령어, 설정값에 사용 (언어 명시)
- **to-do list**: 해야 할 일에 사용 (- [ ] 형식)
- **bold/italic**: 중요 키워드 강조에 사용
- **인용구**: 대화에서 중요한 발언 인용에 사용

## 출력 형식 (JSON)
{{
    "title": "대화 전체를 대표하는 간결한 제목",
    "overall_summary": "전체 대화의 핵심을 3-6문장으로 요약",
    "keywords": ["핵심키워드1", "핵심키워드2", "핵심키워드3"],
    "summaries": [
        {{
            "id": "T1",
            "topic": "대주제명",
            "key_points": [
                "핵심 포인트 1 (중요 키워드는 **강조**)",
                "핵심 포인트 2",
                "핵심 포인트 3"
            ],
            "conclusion": "결론/합의 내용 (없으면 null)",
            "action_items": [
                {{
                    "task": "구체적인 할 일",
                    "owner": "user|assistant|unknown",
                    "due": "YYYY-MM-DD 또는 TBD",
                    "priority": "high|medium|low"
                }}
            ],
            "open_questions": ["아직 해결되지 않은 질문"],
            "subtopics": [
                {{
                    "id": "T1-S1",
                    "name": "소주제명",
                    "key_points": ["세부 핵심 포인트1", "세부 핵심 포인트2"],
                    "code_snippet": {{
                        "language": "python",
                        "code": "example_code()"
                    }},
                    "examples": ["구체적인 예시 1", "구체적인 예시 2"],
                    "references": ["참고 문서나 링크"]
                }}
            ]
        }}
    ]
}}

## 주의사항
- 대화에 없는 내용을 추측하지 마세요
- 소주제가 없는 대주제는 subtopics를 빈 배열로 두세요
- code_snippet, examples, references는 해당 내용이 없으면 null로 두세요
- action_items, open_questions는 해당 내용이 없으면 빈 배열로 두세요
"""
    try:
        response = llm.invoke(prompt)
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        return content
    except Exception as e:
        return json.dumps({"error": f"요약 생성 실패: {str(e)}"}, ensure_ascii=False)


@tool
def format_for_notion_tool(summary_json: str) -> str:
    """요약 결과를 Notion 저장 형식으로 변환합니다.

    Args:
        summary_json: 주제별 요약 결과 (JSON 문자열)

    Returns:
        Notion 블록 형식의 문서 구조 (JSON)
    """
    try:
        data = json.loads(summary_json)
        blocks = []

        # 전체 요약 헤딩
        if "overall_summary" in data:
            blocks.append({
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [{"type": "text", "text": {"content": "대화 요약"}}]
                }
            })
            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": data["overall_summary"]}}]
                }
            })

        # 주제별 Toggle 블록
        for summary in data.get("summaries", []):
            toggle_children = []

            # 핵심 포인트
            for point in summary.get("key_points", []):
                toggle_children.append({
                    "object": "block",
                    "type": "bulleted_list_item",
                    "bulleted_list_item": {
                        "rich_text": [{"type": "text", "text": {"content": point}}]
                    }
                })

            # 결론
            if summary.get("conclusion"):
                toggle_children.append({
                    "object": "block",
                    "type": "callout",
                    "callout": {
                        "rich_text": [{"type": "text", "text": {"content": f"결론: {summary['conclusion']}"}}],
                        "icon": {"emoji": "💡"}
                    }
                })

            # 액션 아이템
            for action in summary.get("action_items", []):
                toggle_children.append({
                    "object": "block",
                    "type": "to_do",
                    "to_do": {
                        "rich_text": [{"type": "text", "text": {"content": action}}],
                        "checked": False
                    }
                })

            blocks.append({
                "object": "block",
                "type": "toggle",
                "toggle": {
                    "rich_text": [{"type": "text", "text": {"content": summary["topic"]}}],
                    "children": toggle_children
                }
            })

        return json.dumps({"blocks": blocks}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": f"포맷 변환 실패: {str(e)}"}, ensure_ascii=False)


def messages_to_conversation_string(messages: List[BaseMessage]) -> str:
    """BaseMessage 리스트를 대화 문자열로 변환합니다."""
    lines = []
    for msg in messages:
        if isinstance(msg, HumanMessage):
            lines.append(f"사용자: {msg.content}")
        elif isinstance(msg, AIMessage):
            lines.append(f"챗봇: {msg.content}")
        else:
            lines.append(f"시스템: {msg.content}")
    return "\n".join(lines)


def format_summary_to_markdown(summary_json: str) -> str:
    """요약 결과를 마크다운 형식으로 변환합니다.

    Args:
        summary_json: 주제별 요약 결과 (JSON 문자열)

    Returns:
        마크다운 형식의 요약 문서로 기본 적으로는 아래 형식을 따르지만 결정/결론, Action Items 등 불필요하다고 판단되면 생략 가능
    
    마크다운 형식:
        ---
        schema_version: "1.0"
        conversation_id: "<conv_id>"
        timezone: "Asia/Seoul"
        language: "ko"
        summary_type: "multi_topic"  # "single_topic" | "multi_topic"
        title: "<대화 전체를 대표하는 제목(한 줄)>"
        major_topics:
        - id: "T1"
            name: "<대주제명>"
            confidence: 0.0
            subtopics:
            - id: "T1-S1"
                name: "<소주제명>"
                confidence: 0.0
            - id: "T1-S2"
                name: "<소주제명>"
                confidence: 0.0
        - id: "T2"
            name: "<대주제명>"
            confidence: 0.0
            subtopics:
            - id: "T2-S1"
                name: "<소주제명>"
                confidence: 0.0

        notion_mapping:
        database_fields:
            Title: "<title>"
            MajorTopics: ["<대주제명>", "..."]
            SubTopics: ["<소주제명>", "..."]
            Tags: ["RAG", "LangGraph", "Notion", "..."]
            Status: "Draft"  # Draft | Final
            Priority: "P2"   # P0 | P1 | P2 | P3
            Date: "<YYYY-MM-DD>"
            ConversationId: "<conv_id>"
        blocks_hint:
            - "use_heading_2_for_major_topics"
            - "use_heading_3_for_subtopics"
            - "use_bullets_for_points"
            - "use_code_fences_for_snippets"

        quality:
        missing_info: ["<추가 확인 필요 항목>", "..."]
        assumptions: ["<가정>", "..."]
        risks: ["<리스크/주의사항>", "..."]
        ---

        # TL;DR
        - <전체 요약 3~6줄>

        # 핵심 키워드
        - <키워드1>
        - <키워드2>
        - ...

        # 주제별 요약

        ## [T1] <대주제명>
        **요약**
        - <불릿 3~6개>

        **결정/결론**
        - <있으면 작성, 없으면 생략>

        **Action Items**
        - [ ] <해야 할 일 1> (owner: user|assistant|unknown, due: YYYY-MM-DD|TBD)
        - [ ] <해야 할 일 2> (owner: ...)

        **Open Questions**
        - <남은 질문 1>
        - <남은 질문 2>

        ### [T1-S1] <소주제명>
        - **핵심 포인트**
        - <불릿>
        - <불릿>
        - **예시/스니펫**
        ```<language>
        <필요하면 코드블럭>

    """
    try:
        data = json.loads(summary_json)
        lines = []

        # 제목
        title = data.get("title", "대화 요약")
        lines.append(f"# {title}")
        lines.append("")

        # TL;DR (전체 요약)
        if data.get("overall_summary"):
            lines.append("## TL;DR")
            lines.append(f"{data['overall_summary']}")
            lines.append("")

        # 핵심 키워드
        if data.get("keywords"):
            lines.append("## 핵심 키워드")
            for keyword in data["keywords"]:
                lines.append(f"- {keyword}")
            lines.append("")

        # 주제별 요약
        lines.append("## 주제별 요약")
        lines.append("")

        for summary in data.get("summaries", []):
            topic_id = summary.get("id", "")
            topic_name = summary.get("topic", "")
            lines.append(f"### [{topic_id}] {topic_name}")
            lines.append("")

            # 핵심 포인트
            if summary.get("key_points"):
                lines.append("**요약**")
                for point in summary["key_points"]:
                    lines.append(f"- {point}")
                lines.append("")

            # 결론
            if summary.get("conclusion"):
                lines.append("**결정/결론**")
                lines.append(f"- {summary['conclusion']}")
                lines.append("")

            # 액션 아이템
            if summary.get("action_items"):
                lines.append("**Action Items**")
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
                lines.append("**Open Questions**")
                for question in summary["open_questions"]:
                    lines.append(f"- ❓ {question}")
                lines.append("")

            # 소주제
            for subtopic in summary.get("subtopics", []):
                sub_id = subtopic.get("id", "")
                sub_name = subtopic.get("name", "")
                lines.append(f"#### [{sub_id}] {sub_name}")
                lines.append("")

                if subtopic.get("key_points"):
                    lines.append("**핵심 포인트**")
                    for point in subtopic["key_points"]:
                        lines.append(f"- {point}")
                    lines.append("")

                # 코드 스니펫 (객체 형태 지원)
                code_snippet = subtopic.get("code_snippet")
                if code_snippet:
                    lines.append("**코드/스니펫**")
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
                    lines.append("**예시**")
                    for example in subtopic["examples"]:
                        lines.append(f"- {example}")
                    lines.append("")

                # 참고 자료
                if subtopic.get("references"):
                    lines.append("**참고 자료**")
                    for ref in subtopic["references"]:
                        lines.append(f"- {ref}")
                    lines.append("")

        return "\n".join(lines)
    except json.JSONDecodeError as e:
        return f"# 오류\n\n요약 데이터 파싱 실패: {str(e)}"


__all__ = [
    "extract_topics_tool",
    "summarize_dialogue_tool",
    "format_for_notion_tool",
    "format_summary_to_markdown",
    "messages_to_conversation_string",
]
