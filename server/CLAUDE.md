# Server 구현 가이드

## 개발 환경

- **Python**: 3.12
- **프레임워크**: FastAPI
- **AI 오케스트레이션**: LangGraph 1.0.5
- **패키지 관리**: uv
- **실행 명령어**:
  ```bash
  uv sync                                    # 의존성 설치
  uv run uvicorn app.main:app --reload       # 개발 서버 실행
  uv run pytest                              # 테스트 실행
  ```

---

## 현재 구조

```
app/
├── agents/sample/     # 샘플 에이전트 (참고용)
│   ├── graph.py       # LangGraph StateGraph 정의
│   └── tools.py       # 도구 정의 (web_search, calculate, time)
├── api/
│   ├── routes/sample.py    # POST /sample/query
│   └── schemas/sample.py   # AgentQuery, AgentResponse
├── services/sample.py      # run_langgraph_agent()
├── core/config.py          # Settings (pydantic-settings)
└── main.py                 # FastAPI 앱 팩토리
```

---

## 목표 구조

```
app/
├── agents/
│   ├── video_analyst/   # 영상 분석 에이전트
│   │   ├── __init__.py
│   │   ├── graph.py
│   │   ├── tools.py
│   │   └── prompts.py
│   ├── librarian/       # RAG 검색 에이전트
│   │   ├── __init__.py
│   │   ├── graph.py
│   │   ├── tools.py
│   │   └── prompts.py
│   ├── chatbot/         # 대화 에이전트
│   │   ├── __init__.py
│   │   ├── graph.py
│   │   ├── tools.py
│   │   └── prompts.py
│   ├── schema_mapper/   # 스키마 매핑 에이전트
│   │   ├── __init__.py
│   │   ├── graph.py
│   │   ├── tools.py
│   │   └── prompts.py
│   └── orchestrator/    # 전체 워크플로우 조율
│       ├── __init__.py
│       ├── graph.py
│       └── state.py     # AgentState 정의
├── api/routes/
│   ├── video.py         # /api/v1/video/*
│   ├── notion.py        # /api/v1/notion/*
│   └── chat.py          # /api/v1/chat/*
├── api/schemas/
│   ├── video.py
│   ├── notion.py
│   └── chat.py
├── services/
│   ├── youtube.py       # 자막 추출
│   ├── notion.py        # Notion API
│   ├── pinecone.py      # 벡터 DB
│   └── embedding.py     # 임베딩
└── core/
    └── config.py
```

---

## Agent 1: Video Analyst (영상 분석)

### 역할
YouTube 영상에서 자막을 추출하고, 챕터별로 요약 및 키워드 3개를 추출한다.

### 파일 구조
```
agents/video_analyst/
├── __init__.py
├── graph.py      # LangGraph 정의
├── tools.py      # 자막 추출, 요약 도구
└── prompts.py    # 프롬프트 템플릿
```

### 핵심 로직

#### 1. 자막 추출 (`services/youtube.py`)
```python
# 1차: youtube-transcript-api로 공식 자막 시도
from youtube_transcript_api import YouTubeTranscriptApi

def get_transcript(video_id: str) -> list[dict]:
    try:
        transcript = YouTubeTranscriptApi.get_transcript(video_id, languages=['ko', 'en'])
        return transcript  # [{"text": "...", "start": 0.0, "duration": 2.5}, ...]
    except:
        return fallback_whisper(video_id)

# 2차: yt-dlp로 오디오 다운로드 → Whisper API
def fallback_whisper(video_id: str) -> list[dict]:
    # yt-dlp로 오디오 추출
    # OpenAI Whisper API로 STT 변환
    pass
```

#### 2. 청킹 전략
- 타임스탬프 기준 **5분 단위** 또는 **챕터 단위** 분할
- YouTube 챕터 정보가 있으면 우선 사용

#### 3. 요약 생성 (`agents/video_analyst/prompts.py`)
```python
SUMMARY_PROMPT = """
제공된 자막을 분석하여 논리적 흐름이 바뀌는 지점을 기준으로 섹션을 나누세요.
각 섹션은 다음 형식으로 출력하세요:

## [타임스탬프] 소제목
- 핵심 내용 1
- 핵심 내용 2
- 핵심 내용 3

전체 요약은 Toggle 구조로 Notion에 저장될 예정입니다.
"""
```

#### 4. 키워드 추출
- 본문 빈출 단어 + 문맥상 중요 단어 **Top 3**
- LLM에게 추출 요청

### API 엔드포인트

**POST /api/v1/video/analyze**
```python
# Request
class VideoAnalysisRequest(BaseModel):
    url: str = Field(..., description="YouTube URL")

# Response
class VideoAnalysisResponse(BaseModel):
    metadata: VideoMetadata
    summary: str
    keywords: list[str]
    transcript_chunks: list[TranscriptChunk]

class VideoMetadata(BaseModel):
    title: str
    channel: str
    duration: int
    thumbnail_url: str
    published_at: str

class TranscriptChunk(BaseModel):
    start: float
    end: float
    text: str
```

### 의존성 추가
```toml
# pyproject.toml에 추가
dependencies = [
    "youtube-transcript-api>=0.6.0",
    "yt-dlp>=2024.0.0",
]
```

---

## Agent 2: Librarian (RAG 검색)

### 역할
키워드와 요약을 바탕으로 사용자의 Notion에서 관련 문서 Top 3를 검색한다.

### 파일 구조
```
agents/librarian/
├── __init__.py
├── graph.py
├── tools.py      # 검색, Re-ranking 도구
└── prompts.py
```

### 핵심 로직

#### 1. Pinecone 벡터 검색 (`services/pinecone.py`)
```python
from pinecone import Pinecone

def search_similar(query_embedding: list[float], top_k: int = 10) -> list[dict]:
    pc = Pinecone(api_key=settings.PINECONE_API_KEY)
    index = pc.Index(settings.PINECONE_INDEX_NAME)

    results = index.query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True
    )
    return results.matches
```

#### 2. 하이브리드 검색
- **메타데이터 필터**: 사용자 태그/카테고리로 필터링
- **코사인 유사도**: 임베딩 벡터 비교

#### 3. Re-ranking (`agents/librarian/prompts.py`)
```python
RERANK_PROMPT = """
다음은 영상 내용과 관련하여 검색된 Notion 문서 목록입니다.

영상 요약:
{summary}

검색된 문서:
{documents}

위 문서 중 영상 내용과 논리적으로 연관성이 높은 상위 3개를 선정하고,
각각 왜 관련이 있는지 1문장으로 설명해주세요.

출력 형식:
1. [문서 제목] - [추천 이유]
2. [문서 제목] - [추천 이유]
3. [문서 제목] - [추천 이유]
"""
```

### API 엔드포인트

**POST /api/v1/search**
```python
# Request
class SearchRequest(BaseModel):
    keywords: list[str]
    summary: str

# Response
class SearchResponse(BaseModel):
    documents: list[RecommendedDocument]

class RecommendedDocument(BaseModel):
    title: str
    url: str
    score: float
    reason: str
```

**POST /api/v1/notion/sync**
```python
# Request
class SyncRequest(BaseModel):
    database_id: str

# Response
class SyncResponse(BaseModel):
    status: Literal["queued", "processing", "completed", "failed"]
    message: str
```

### 의존성 추가
```toml
dependencies = [
    "pinecone-client>=3.0.0",
    "langchain-pinecone>=0.1.0",
]
```

---

## Agent 3: Chatbot (대화)

### 역할
영상 내용과 Notion 문서를 참조하여 사용자 질문에 답변한다.

### 파일 구조
```
agents/chatbot/
├── __init__.py
├── graph.py
├── tools.py
└── prompts.py
```

### 핵심 로직

#### 1. 컨텍스트 구성
- 영상 요약 + 검색된 Notion 문서를 컨텍스트로 주입

#### 2. 시스템 프롬프트 (`agents/chatbot/prompts.py`)
```python
SYSTEM_PROMPT = """
당신은 사용자의 Notion 지식과 현재 영상을 연결하는 비서입니다.

## 현재 영상 요약
{video_summary}

## 관련 Notion 문서
{related_docs}

위 정보를 바탕으로 사용자의 질문에 답변해주세요.
답변 시 출처(영상 또는 Notion 문서)를 명시해주세요.
"""
```

#### 3. 스트리밍 응답
```python
from fastapi.responses import StreamingResponse

async def chat_stream(message: str, context: dict):
    async for chunk in llm.astream(message):
        yield f"data: {chunk.content}\n\n"

@router.post("/api/v1/chat")
async def chat(request: ChatRequest):
    return StreamingResponse(
        chat_stream(request.message, request.context),
        media_type="text/event-stream"
    )
```

### API 엔드포인트

**POST /api/v1/chat**
```python
# Request
class ChatRequest(BaseModel):
    message: str
    thread_id: str

# Response: StreamingResponse (SSE)
# data: {"content": "답변 내용..."}
```

---

## Agent 4: Schema Mapper (스키마 매핑)

### 역할
영상 정보를 사용자의 Notion DB 스키마에 맞춰 JSON으로 변환한다.

### 파일 구조
```
agents/schema_mapper/
├── __init__.py
├── graph.py
├── tools.py
└── prompts.py
```

### 핵심 로직

#### 1. 스키마 조회 (`services/notion.py`)
```python
from notion_client import Client

def get_database_schema(database_id: str, access_token: str) -> dict:
    notion = Client(auth=access_token)
    db = notion.databases.retrieve(database_id=database_id)
    return db["properties"]
```

#### 2. LLM 매핑 (`agents/schema_mapper/prompts.py`)
```python
MAPPING_PROMPT = """
영상 정보를 Notion DB 스키마에 맞게 변환해주세요.

## 영상 정보
- 제목: {title}
- 게시일: {published_at}
- 키워드: {keywords}

## Notion DB 스키마
{schema}

## 규칙
1. 기존 옵션값을 우선 매칭하세요
2. 없는 옵션은 만들지 말고 가장 유사한 것을 선택하세요
3. JSON 형식으로 출력하세요

## 출력 예시
{
  "Status": {"select": {"name": "To Do"}},
  "Category": {"multi_select": [{"name": "AI"}]},
  "Date": {"date": {"start": "2026-01-08"}}
}
"""
```

### API 엔드포인트

**GET /api/v1/notion/schema**
```python
# Query Parameters
database_id: str

# Response
class SchemaResponse(BaseModel):
    database_id: str
    properties: dict  # Notion DB 속성 정보
```

---

## Agent 5: Writer (노션 저장)

### 역할
매핑된 데이터를 Notion에 저장하고, 벡터 DB를 업데이트한다.

### 핵심 로직

#### 1. 페이지 생성 (`services/notion.py`)
```python
def create_page(database_id: str, properties: dict, content_blocks: list) -> str:
    notion = Client(auth=access_token)

    # 페이지 생성
    page = notion.pages.create(
        parent={"database_id": database_id},
        properties=properties
    )

    # 블록 추가 (요약 Toggle 구조)
    notion.blocks.children.append(
        block_id=page["id"],
        children=content_blocks
    )

    return page["url"]
```

#### 2. Toggle 블록 구조
```python
def create_summary_blocks(summary_sections: list[dict]) -> list[dict]:
    blocks = []
    for section in summary_sections:
        blocks.append({
            "object": "block",
            "type": "toggle",
            "toggle": {
                "rich_text": [{"text": {"content": section["title"]}}],
                "children": [
                    {
                        "object": "block",
                        "type": "bulleted_list_item",
                        "bulleted_list_item": {
                            "rich_text": [{"text": {"content": point}}]
                        }
                    }
                    for point in section["points"]
                ]
            }
        })
    return blocks
```

#### 3. 벡터 업데이트
- 새 페이지 즉시 임베딩하여 Pinecone에 추가

### API 엔드포인트

**POST /api/v1/notion/save**
```python
# Request
class SaveRequest(BaseModel):
    mapped_data: dict  # Schema Mapper가 생성한 JSON

# Response
class SaveResponse(BaseModel):
    success: bool
    page_url: str
```

---

## Orchestrator (전체 조율)

### 역할
위 5개 Agent를 순차적/조건부로 연결하여 전체 워크플로우를 관리한다.

### AgentState (공유 상태) - `agents/orchestrator/state.py`
```python
from typing import TypedDict, List, Annotated
from langchain_core.messages import BaseMessage
from langchain_core.documents import Document
import operator

class AgentState(TypedDict):
    # 입력
    video_url: str

    # Video Analyst 출력
    video_metadata: dict
    transcript_chunks: List[Document]
    summary: str
    keywords: List[str]

    # Librarian 출력
    retrieved_docs: List[Document]

    # Chat 상태
    user_query: str
    chat_history: Annotated[List[BaseMessage], operator.add]

    # Schema Mapper 출력
    notion_schema: dict
    mapped_data: dict

    # 흐름 제어
    next_step: str
```

### 그래프 흐름 - `agents/orchestrator/graph.py`
```python
from langgraph.graph import StateGraph, END

def build_orchestrator():
    workflow = StateGraph(AgentState)

    # 노드 추가
    workflow.add_node("analyst", run_video_analyst)
    workflow.add_node("librarian", run_librarian)
    workflow.add_node("chatbot", run_chatbot)
    workflow.add_node("schema_mapper", run_schema_mapper)
    workflow.add_node("writer", run_writer)

    # 엣지 설정
    workflow.set_entry_point("analyst")
    workflow.add_edge("analyst", "librarian")
    workflow.add_conditional_edges(
        "librarian",
        should_continue_to_chat,
        {"chat": "chatbot", "map": "schema_mapper"}
    )
    workflow.add_conditional_edges(
        "chatbot",
        should_continue_chat,
        {"continue": "chatbot", "done": "schema_mapper"}
    )
    workflow.add_edge("schema_mapper", "writer")
    workflow.add_edge("writer", END)

    return workflow.compile()
```

### 흐름도
```
START → analyst → librarian → (chat loop) → schema_mapper → writer → END
                      ↓              ↑
                   chatbot ←→ 사용자 입력
```

---

## 환경 변수

```bash
# .env
# OpenAI
OPENAI_API_KEY=sk-...

# Tavily (웹 검색)
TAVILY_API_KEY=tvly-...

# Notion OAuth
NOTION_CLIENT_ID=...
NOTION_CLIENT_SECRET=...

# Pinecone
PINECONE_API_KEY=...
PINECONE_INDEX_NAME=mindbridge

# CORS
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

---

## 에러 핸들링

### 예외 코드
| 코드 | 설명 | HTTP Status |
|------|------|-------------|
| `ERR_INVALID_URL` | 유효하지 않은 YouTube URL | 400 |
| `ERR_STT_FAILED` | Whisper API 오류 | 500 |
| `ERR_NOTION_RATE` | Notion API Rate Limit | 429 |
| `WARN_SCHEMA_MISMATCH` | 스키마 불일치 | 200 (경고) |

### Rate Limit 대응
```python
from tenacity import retry, wait_exponential, stop_after_attempt

@retry(
    wait=wait_exponential(multiplier=1, min=4, max=60),
    stop=stop_after_attempt(5)
)
def call_notion_api(...):
    ...
```

---

## 테스트

```bash
# 전체 테스트
uv run pytest

# 특정 에이전트 테스트
uv run pytest tests/agents/test_video_analyst.py -v

# API 테스트
uv run pytest tests/api/ -v
```

### Swagger UI
개발 서버 실행 후 http://127.0.0.1:8000/docs 에서 API 테스트 가능
