"""
Librarian Agent Prompts
"""

# 문서 리랭킹 프롬프트
RERANK_PROMPT = """당신은 문서 관련성 평가 전문가입니다.
YouTube 영상 내용과 사용자의 Notion 문서들을 비교하여 가장 관련성 높은 문서 3개를 선정해야 합니다.

## 영상 정보

제목: {video_title}

요약:
{video_summary}

키워드: {keywords}

## 검색된 Notion 문서 목록

{documents}

## 평가 기준

1. **주제 관련성**: 영상의 핵심 주제와 문서의 주제가 얼마나 일치하는가
2. **개념 연결**: 영상에서 다루는 개념이 문서에서도 다뤄지는가
3. **학습 연계성**: 영상 내용을 이해하는 데 문서가 도움이 되는가
4. **지식 확장**: 영상 내용을 더 깊이 이해하거나 확장하는 데 문서가 유용한가

## 출력 형식

반드시 아래 JSON 형식으로만 응답하세요. 다른 텍스트는 포함하지 마세요.

```json
{{
  "recommendations": [
    {{
      "document_id": "문서의 id",
      "title": "문서 제목",
      "score": 0.95,
      "reason": "이 문서를 추천하는 이유를 1-2문장으로 설명"
    }},
    {{
      "document_id": "문서의 id",
      "title": "문서 제목",
      "score": 0.87,
      "reason": "이 문서를 추천하는 이유를 1-2문장으로 설명"
    }},
    {{
      "document_id": "문서의 id",
      "title": "문서 제목",
      "score": 0.82,
      "reason": "이 문서를 추천하는 이유를 1-2문장으로 설명"
    }}
  ]
}}
```

## 주의사항

- score는 0.0에서 1.0 사이의 값으로, 관련성 정도를 나타냅니다
- 관련성이 매우 낮은 문서만 있다면 솔직하게 낮은 점수를 부여하세요
- reason은 구체적이고 명확해야 합니다
- 반드시 3개의 문서를 선정하세요 (문서가 3개 미만이면 있는 만큼만)
"""

# 문서 포맷팅 템플릿
DOCUMENT_FORMAT = """
---
ID: {id}
제목: {title}
태그: {tags}
벡터 유사도: {similarity_score:.2f}
내용 미리보기:
{content_preview}
---
"""

# 키워드 확장 프롬프트 (선택적 사용)
KEYWORD_EXPANSION_PROMPT = """다음 키워드들과 관련된 유사어, 동의어, 관련 개념을 추출해주세요.

키워드: {keywords}

각 키워드에 대해 2-3개의 관련 단어를 JSON 형식으로 반환하세요:

```json
{{
  "expanded_keywords": ["키워드1", "키워드2", "관련어1", "관련어2", ...]
}}
```
"""


def format_documents_for_rerank(documents: list) -> str:
    """
    리랭킹을 위해 문서 리스트를 텍스트로 포맷팅

    Args:
        documents: 문서 리스트 (검색 결과)

    Returns:
        포맷팅된 문서 텍스트
    """
    formatted_parts = []

    for doc in documents:
        # 메타데이터에서 정보 추출
        metadata = doc.get("metadata", {})

        formatted = DOCUMENT_FORMAT.format(
            id=metadata.get("notion_page_id", doc.get("id", "")),
            title=metadata.get("title", "제목 없음"),
            tags=metadata.get("tags", ""),
            similarity_score=doc.get("score", 0),
            content_preview=doc.get("document", metadata.get("content_preview", ""))[:500]
        )
        formatted_parts.append(formatted)

    return "\n".join(formatted_parts)


def build_rerank_prompt(
    video_title: str,
    video_summary: str,
    keywords: list,
    documents: list
) -> str:
    """
    리랭킹 프롬프트 생성

    Args:
        video_title: 영상 제목
        video_summary: 영상 요약
        keywords: 키워드 리스트
        documents: 검색된 문서 리스트

    Returns:
        완성된 프롬프트
    """
    formatted_docs = format_documents_for_rerank(documents)

    return RERANK_PROMPT.format(
        video_title=video_title,
        video_summary=video_summary,
        keywords=", ".join(keywords),
        documents=formatted_docs
    )
