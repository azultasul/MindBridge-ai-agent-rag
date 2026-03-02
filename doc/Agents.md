# MindBridge Agents 분석 문서

MindBridge 프로젝트에서 사용되는 AI 에이전트들의 구조, 역할, 구성 요소를 정리한 문서입니다.

---

## 목차

1. [아키텍처 개요](#아키텍처-개요)
2. [Video Analyst](#1-video-analyst-에이전트)
3. [Chatbot](#2-chatbot-에이전트)
4. [Librarian](#3-librarian-에이전트)
5. [Dialogue Summary](#4-dialogue-summary-에이전트)
6. [Shared 모듈](#5-shared-모듈)
7. [에이전트 간 상호작용](#에이전트-간-상호작용)

---

## 아키텍처 개요

```
server/app/agents/
├── __init__.py              # 에이전트 모듈 export
├── chatbot/                  # 채팅 에이전트
│   ├── graph.py             # 채팅 로직 및 RAG 검색
│   └── prompts.py           # 시스템 프롬프트
├── dialogue_summary/         # 대화 요약 에이전트
│   ├── graph.py             # LangGraph 워크플로우
│   └── tools.py             # 주제 추출/요약 도구
├── librarian/                # 벡터 DB 관리 에이전트
│   ├── graph.py             # LangGraph 워크플로우
│   ├── tools.py             # 벡터 DB 작업 도구
│   └── services/
│       ├── vector_store.py  # ChromaDB 래퍼 (re-export)
│       └── rag.py           # RAG 검색 파이프라인
├── video_analyst/            # 영상 분석 에이전트
│   ├── graph.py             # LangGraph 워크플로우
│   ├── tools.py             # 분석 도구
│   └── prompts.py           # 프롬프트 템플릿
└── shared/                   # 공유 유틸리티
    └── formatting.py        # 마크다운/통합 형식 변환
```

### 공통 패턴

- **LangGraph StateGraph**: 모든 에이전트가 `StateGraph` 기반 워크플로우 사용
- **TypedDict 상태 정의**: 각 에이전트별 명확한 상태 스키마
- **LRU 캐싱**: `@lru_cache`로 컴파일된 그래프 재사용
- **조건부 엣지**: 에러 발생 시 워크플로우 조기 종료

---

## 1. Video Analyst 에이전트

### 역할

YouTube 영상 URL을 입력받아 자막을 추출하고, AI를 통해 구조화된 요약, 키워드, 핵심 개념, 핵심 순간을 생성합니다.

### 파일 구조

```
video_analyst/
├── __init__.py
├── graph.py      # LangGraph 워크플로우
├── tools.py      # 분석 도구 (LLM 호출)
└── prompts.py    # 프롬프트 템플릿
```

### 상태 정의 (VideoAnalystState)

| 필드 | 타입 | 설명 |
|------|------|------|
| `video_url` | `str` | 입력 YouTube URL |
| `video_id` | `str` | 추출된 영상 ID |
| `error` | `str \| None` | 에러 메시지 |
| `transcript_segments` | `list` | 원본 자막 세그먼트 (벡터 저장용) |
| `metadata` | `dict \| None` | 영상 메타데이터 (제목, 채널, 길이 등) |
| `transcript_chunks` | `list[dict]` | 청크화된 자막 |
| `full_transcript` | `str` | 전체 자막 텍스트 |
| `summary` | `dict \| None` | 구조화된 요약 |
| `keywords` | `list[str]` | 핵심 키워드 3개 |
| `concepts` | `list[dict]` | 핵심 개념 리스트 |
| `key_moments` | `list[dict]` | 핵심 순간 리스트 |
| `summary_markdown` | `str` | 마크다운 형식 요약 |

### 그래프 다이어그램

```mermaid
flowchart TD
    __start__([__start__])
    validate_url[validate_url]
    fetch_metadata[fetch_metadata]
    fetch_transcript[fetch_transcript]
    analyze_content[analyze_content]
    store_vectors[store_vectors]
    __end__([__end__])

    __start__ --> validate_url
    validate_url -->|continue| fetch_metadata
    validate_url -->|error| __end__
    fetch_metadata -->|continue| fetch_transcript
    fetch_metadata -->|error| __end__
    fetch_transcript -->|continue| analyze_content
    fetch_transcript -->|error| __end__
    analyze_content -->|continue| store_vectors
    analyze_content -->|error| __end__
    store_vectors --> __end__
```

| 노드 | 역할 |
|------|------|
| `validate_url` | YouTube URL 검증 및 video_id 추출 |
| `fetch_metadata` | 영상 메타데이터 가져오기 (제목, 채널, 길이, 썸네일) |
| `fetch_transcript` | 자막 추출 및 청킹 |
| `analyze_content` | **통합 LLM 분석** (1회 호출로 요약+키워드+개념+핵심순간) |
| `store_vectors` | 벡터 DB에 자막 청크 저장 (선택적) |

### 사용 도구

| 도구 | 설명 |
|------|------|
| `fetch_video_info` | YouTube URL에서 메타데이터 + 자막 추출 (@tool 데코레이터) |
| `analyze_video_combined` | 통합 분석 함수 (요약, 키워드, 개념, 핵심순간) |
| `generate_summary` | 영상 요약 생성 |
| `extract_keywords` | 키워드 3개 추출 |
| `extract_concepts` | 핵심 개념/용어 추출 |
| `detect_key_moments` | 핵심 순간 감지 |

### 사용 LLM

- **모델**: `gpt-4o-mini`
- **Temperature**: 0 (결정적 출력)

### 프롬프트 구조

1. **COMBINED_ANALYSIS_SYSTEM_PROMPT**: 통합 분석 지침
   - 섹션별 요약 (2-10개 섹션)
   - 키워드 3개 (영어 원어 권장)
   - 핵심 개념 3-10개
   - 핵심 순간 3-10개 (intro, key_point, example, warning, tip, conclusion)

---

## 2. Chatbot 에이전트

### 역할

분석된 영상 내용과 사용자의 Notion 문서를 참조하여 질문에 답변합니다. RAG(Retrieval-Augmented Generation) 방식으로 관련 컨텍스트를 검색하여 응답합니다.

### 파일 구조

```
chatbot/
├── __init__.py
├── graph.py      # 채팅 로직 (RAG 검색 포함)
└── prompts.py    # 시스템 프롬프트
```

### 상태 정의 (ChatState)

| 필드 | 타입 | 설명 |
|------|------|------|
| `video_id` | `str` | 현재 영상 ID |
| `video_title` | `str` | 영상 제목 |
| `video_channel` | `str` | 채널명 |
| `video_summary` | `str` | 영상 요약 |
| `transcript` | `str` | 자막 (deprecated, RAG로 대체) |
| `related_docs` | `list[dict]` | 관련 Notion 문서 |
| `messages` | `Sequence[BaseMessage]` | 대화 기록 |

### 아키텍처 특징

> **Note**: Chatbot은 단순 구조이므로 StateGraph 대신 직접 함수 호출을 사용합니다.

### 흐름 다이어그램

```mermaid
flowchart TD
    A[사용자 메시지 입력] --> B{관련 노션 문서<br/>요청인가?}

    B -->|Yes| C[get_recommended_docs]
    C --> D[추천 문서 목록 반환]

    B -->|No| E[search_relevant_segments]
    E --> F[RAG 검색<br/>Bi-Encoder]
    F --> G[영상 자막 + 노션 문서<br/>컨텍스트 수집]
    G --> H[build_system_message]
    H --> I[LLM 호출<br/>gpt-4o-mini]
    I --> J{스트리밍 모드?}

    J -->|Yes| K[stream_chatbot<br/>AsyncIterator]
    J -->|No| L[run_chatbot<br/>동기 응답]

    K --> M[응답 반환]
    L --> M
    D --> M
```

### 주요 함수

| 함수 | 설명 |
|------|------|
| `run_chatbot()` | 동기 버전 채팅 |
| `stream_chatbot()` | **스트리밍 버전** (AsyncIterator) |
| `search_relevant_segments()` | RAG 검색 (Bi-Encoder 기반) |
| `get_recommended_docs()` | 영상 기반 Notion 문서 추천 |
| `format_search_results()` | 검색 결과 포맷팅 (영상/노션 구분) |
| `build_system_message()` | 컨텍스트 기반 시스템 메시지 생성 |

### RAG 검색 흐름

```
1. 사용자 질문 입력
2. search_relevant_segments() 호출
   └─ librarian/tools.search_contexts() 호출
      └─ RAG.retrieve() (Bi-Encoder 검색)
3. 영상 자막 + 노션 문서에서 관련 청크 검색
4. 검색 결과를 시스템 프롬프트에 포함
5. LLM 응답 생성 (타임스탬프 링크 포함)
```

### 시스템 프롬프트 구조

```
SYSTEM_PROMPT:
├── 역할 설명
├── 현재 영상 정보 (제목, 채널, ID)
├── 영상 요약
├── 관련 자막 (RAG 검색 결과)
├── 관련 Notion 문서 (있는 경우)
└── 답변 지침
    ├── 타임스탬프 링크 필수 포함
    ├── Notion 문서 출처 명시
    └── 영상에 없는 내용은 "다루지 않음" 응답
```

### 사용 LLM

- **모델**: `gpt-4o-mini`
- **Temperature**: 0.7 (자연스러운 대화)
- **Streaming**: 지원

---

## 3. Librarian 에이전트

### 역할

벡터 데이터베이스(ChromaDB)를 관리하고 RAG 서비스를 제공합니다. 4가지 주요 액션을 수행합니다.

### 파일 구조

```
librarian/
├── __init__.py       # 모듈 설명
├── graph.py          # LangGraph 워크플로우
├── tools.py          # 벡터 DB 작업 도구
└── services/
    ├── __init__.py
    ├── vector_store.py  # VectorStore re-export
    └── rag.py           # RAG 검색 파이프라인
```

### 상태 정의 (LibrarianState)

| 필드 | 타입 | 설명 |
|------|------|------|
| `action` | `Literal["video2db", "notion2db", "recommend_docs", "search_contexts"]` | 수행할 액션 |
| `input_data` | `dict[str, Any]` | 액션별 입력 데이터 |
| `result` | `dict[str, Any] \| None` | 실행 결과 |
| `error` | `str \| None` | 에러 메시지 |

### 그래프 다이어그램

```mermaid
flowchart TD
    __start__([__start__])
    video2db[video2db]
    notion2db[notion2db]
    recommend_docs[recommend_docs]
    search_contexts[search_contexts]
    error[error]
    __end__([__end__])

    __start__ -->|action=video2db| video2db
    __start__ -->|action=notion2db| notion2db
    __start__ -->|action=recommend_docs| recommend_docs
    __start__ -->|action=search_contexts| search_contexts
    __start__ -->|unknown action| error

    video2db --> __end__
    notion2db --> __end__
    recommend_docs --> __end__
    search_contexts --> __end__
    error --> __end__
```

### 액션별 기능

| 액션 | 입력 | 출력 | 설명 |
|------|------|------|------|
| `video2db` | 영상 분석 결과 | `{success, chunks_stored}` | 영상 자막 청크를 벡터 DB에 저장 |
| `notion2db` | Notion 문서 리스트 | `{success, docs_stored, chunks_stored}` | Notion 문서를 청크화하여 저장 |
| `recommend_docs` | 영상 분석 결과 | `{success, recommendations[]}` | 영상 기반 관련 Notion 문서 Top 3 추천 |
| `search_contexts` | 쿼리, video_id | `{success, results[]}` | 채팅용 컨텍스트 검색 (RAG) |

### 주요 도구 함수

| 함수 | 설명 |
|------|------|
| `video2db()` | 영상 분석 결과를 벡터 DB에 저장 |
| `notion2db()` | Notion 문서를 청크 분할 후 저장 |
| `split_markdown()` | 마크다운 텍스트를 H1 헤딩 기준으로 청크 분할 |
| `recommend_docs()` | 2단계 추천 (키워드 필터링 → 청크 비교) |
| `search_contexts()` | RAG 검색 (Bi-Encoder 기반) |
| `search_notion_by_keyword()` | 키워드 기반 Notion 문서 검색 |
| `get_stats()` | DB 통계 조회 |
| `reset_db()` | DB 초기화 |

### 문서 추천 알고리즘 (recommend_docs)

```
노션 문서 5개 이하:
  → 전체 문서 반환 (필터링/리랭킹 생략)

노션 문서 6개 이상:
  1단계: 키워드 기반 검색으로 후보 문서 선별
  2단계: 영상 청크 ↔ 후보 노션 청크 비교
  3단계: 점수 집계 후 Top K 반환
```

### 서비스 레이어

#### VectorStore (ChromaDB 래퍼)

```python
from app.services.vector_store import VectorStore  # re-export
```

#### RAG 파이프라인

```python
class RAG:
    """Bi-Encoder 기반 벡터 유사도 검색"""

    def retrieve(query, video_id, top_k) -> List[Dict]:
        """영상 + 노션 청크에서 관련 문서 검색"""
        1. video_chunks 검색 (top_k // 2 + 5)
        2. notion_chunks 검색 (top_k // 2 + 5)
        3. 결과 합치기 + 점수 정렬
        4. 상위 top_k 반환
```

---

## 4. Dialogue Summary 에이전트

### 역할

사용자와 챗봇 간의 대화 내용을 분석하여 주제별로 정리하고 요약합니다. Notion 저장 형식과 마크다운 형식으로 변환합니다.

### 파일 구조

```
dialogue_summary/
├── __init__.py
├── graph.py      # LangGraph 워크플로우
└── tools.py      # 주제 추출/요약 도구
```

### 상태 정의 (DialogueSummaryState)

| 필드 | 타입 | 설명 |
|------|------|------|
| `messages` | `Sequence[BaseMessage]` | 입력 대화 메시지 |
| `conversation_text` | `str` | 요약할 대화 내용 (문자열) |
| `topics` | `str` | 추출된 주제 (JSON) |
| `summary` | `str` | 주제별 요약 (JSON) |
| `notion_blocks` | `str` | Notion 블록 형식 |
| `markdown` | `str` | 마크다운 형식 |
| `current_step` | `str` | 현재 처리 단계 |

### 그래프 다이어그램

```mermaid
flowchart TD
    __start__([__start__])
    extract_topics[extract_topics]
    summarize[summarize]
    format[format]
    __end__([__end__])

    __start__ --> extract_topics
    extract_topics -->|topics_extracted| summarize
    extract_topics -->|end| __end__
    summarize -->|summarized| format
    summarize -->|end| __end__
    format --> __end__
```

| 노드 | 역할 |
|------|------|
| `extract_topics` | 대화에서 대주제/소주제 추출 |
| `summarize` | 주제별 상세 요약 생성 |
| `format` | Notion 블록 형식 + 마크다운 변환 |

### 사용 도구 (@tool)

| 도구 | 입력 | 출력 | 설명 |
|------|------|------|------|
| `extract_topics_tool` | 대화 내용 | JSON (topics[]) | 대주제/소주제 구조 추출 |
| `summarize_dialogue_tool` | 대화 + 주제 | JSON (summaries[]) | 주제별 상세 요약 |
| `format_for_notion_tool` | 요약 JSON | Notion blocks | Toggle 블록 형식 변환 |

### 출력 형식 예시

```json
{
  "page_title": "React 상태관리 방법 논의",
  "title": "대화 요약",
  "overall_summary": "전체 요약...",
  "keywords": ["React", "useState", "Redux"],
  "summaries": [
    {
      "id": "T1",
      "topic": "useState 사용법",
      "key_points": ["...", "..."],
      "conclusion": "...",
      "action_items": [
        {"task": "...", "owner": "user", "due": "TBD", "priority": "high"}
      ],
      "subtopics": [
        {"id": "T1-S1", "name": "초기값 설정", "key_points": [...]}
      ]
    }
  ]
}
```

### 사용 LLM

- **모델**: `gpt-4.1-nano`
- **Temperature**: 0

---

## 5. Shared 모듈

### 파일 구조

```
shared/
└── formatting.py    # 요약 포맷팅 유틸리티
```

### 주요 함수

| 함수 | 설명 |
|------|------|
| `format_summary_to_markdown()` | 요약 JSON → 마크다운 변환 |
| `transform_video_summary_to_unified()` | 영상 요약 → 통합 형식 변환 |

### 타입 정의

```python
class UnifiedSummary(TypedDict):
    title: str
    overall_summary: str
    keywords: list[str]
    summaries: list[TopicSummary]

class TopicSummary(TypedDict):
    id: str
    topic: str
    key_points: list[str]
    conclusion: Optional[str]
    action_items: list[ActionItem]
    open_questions: list[str]
    subtopics: list[Subtopic]
```

### 마크다운 출력 형식

```markdown
# Title
- overall summary

## 핵심 키워드 (선택적)
- keyword1
- keyword2

## Major Topic (타임스탬프)
- key_point 1
- key_point 2
- 결론 (있는 경우)
- [ ] Action Item (있는 경우)

### Subtopic
- 세부 내용
- 코드 스니펫 (있는 경우)
```

---

## 에이전트 간 상호작용

### 전체 데이터 흐름

```mermaid
flowchart TB
    subgraph User["사용자"]
        A[YouTube URL 입력]
        B[채팅 질문]
        C[대화 저장 요청]
    end

    subgraph VideoAnalyst["Video Analyst"]
        VA1[URL 검증]
        VA2[메타데이터 추출]
        VA3[자막 추출]
        VA4[LLM 분석]
        VA5[요약/키워드/개념]
    end

    subgraph Librarian["Librarian"]
        L1[(Vector DB)]
        L2[video2db]
        L3[notion2db]
        L4[search_contexts]
        L5[recommend_docs]
    end

    subgraph Chatbot["Chatbot"]
        CB1[RAG 검색]
        CB2[컨텍스트 구성]
        CB3[LLM 응답 생성]
    end

    subgraph DialogueSummary["Dialogue Summary"]
        DS1[주제 추출]
        DS2[요약 생성]
        DS3[Notion/마크다운 변환]
    end

    A --> VA1 --> VA2 --> VA3 --> VA4 --> VA5
    VA5 --> L2 --> L1

    B --> CB1
    CB1 --> L4
    L4 --> L1
    L1 --> CB2
    L5 --> CB2
    CB2 --> CB3

    C --> DS1 --> DS2 --> DS3
```

### 에이전트 의존성

| 에이전트 | 의존하는 에이전트/모듈 |
|----------|----------------------|
| Video Analyst | `services/youtube`, `shared/formatting` |
| Chatbot | Librarian (`recommend_docs`, `search_contexts`), `services/vector_store` |
| Librarian | `services/vector_store` |
| Dialogue Summary | `shared/formatting` |

### API 엔드포인트 매핑

| 엔드포인트 | 에이전트 |
|------------|----------|
| `POST /api/v1/video/analyze` | Video Analyst |
| `POST /api/v1/chat` | Chatbot |
| `POST /api/v1/librarian/*` | Librarian |
| `POST /api/v1/dialogue/summarize` | Dialogue Summary |

---

## 기술 스택 요약

| 구성 요소 | 기술 |
|-----------|------|
| AI 프레임워크 | LangGraph 1.0.5, LangChain |
| LLM | OpenAI GPT-4o-mini, GPT-4.1-nano |
| 벡터 DB | ChromaDB (OpenAI Embeddings) |
| 웹 프레임워크 | FastAPI |
| 패키지 관리 | uv (Python 3.12) |
