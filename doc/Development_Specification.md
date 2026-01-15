# MindBridge v2.0 개발 명세서 (Updated)

## 1. 프로젝트 개요 및 아키텍처

- **프로젝트명**: MindBridge (Web Service)
- **목표**: YouTube 영상 지식 추출 및 개인화된 Notion RAG 연동 서비스
- **핵심 가치**: Context-Aware Storage (단순 저장이 아닌, 기존 지식 그래프 내 적절한 위치에 매핑)

### 1.1 시스템 아키텍처 (High-Level)

```
[Client: Next.js 16] <--> [API Gateway: FastAPI] <--> [Orchestrator: LangGraph]
                                      |
                       ---------------------------------
                       |               |               |
                 [Video Service] [Notion Service] [Vector Store]
                 (yt-dlp/Whisper) (Official API)   (ChromaDB)
```

### 1.2 기술 스택 (구현 완료)

| **구분**          | **기술 스택**                                           | **선정 사유**                                     |
| ----------------- | ------------------------------------------------------- | ------------------------------------------------- |
| **Frontend**      | Next.js 16 (App Router), TailwindCSS 4, TanStack Query  | React 19 지원, 최신 스트리밍 UI                   |
| **Backend**       | Python 3.12+, FastAPI, uv                               | 비동기 처리 우수, LangChain/Graph와의 호환성 최상 |
| **AI Framework**  | **LangGraph 1.0.5**, LangChain                          | 순환형 에이전트 흐름 제어, State 관리 용이        |
| **LLM**           | GPT-4o-mini (Summary/Chat)                              | 비용 효율적인 요약 및 대화 처리                   |
| **Vector DB**     | **ChromaDB (PersistentClient)**                         | 로컬 영구 저장, 무료, 빠른 개발                   |
| **Embedding**     | sentence-transformers/all-MiniLM-L6-v2 (384차원)        | 한국어/영어 지원, 빠른 추론                       |
| **Cross-Encoder** | ms-marco-MiniLM-L-6-v2                                  | Re-ranking용 고정밀 모델                          |
| **Integration**   | Notion API, yt-dlp, youtube-transcript-api, Whisper.cpp | 안정적인 외부 데이터 수집                         |

---

## 2. 폴더 구조 (현재 구현)

```
server/
├── app/
│   ├── agents/
│   │   ├── video_analyst/       # 영상 분석 에이전트
│   │   │   ├── graph.py         # LangGraph 워크플로우
│   │   │   ├── tools.py         # 자막 추출, 요약 도구
│   │   │   └── prompts.py       # 프롬프트 템플릿
│   │   ├── chatbot/             # 대화 에이전트
│   │   │   ├── graph.py         # 스트리밍 채팅 + RAG 검색
│   │   │   └── prompts.py       # 시스템 프롬프트
│   │   ├── librarian/     # RAG 검색 에이전트
│   │   │   ├── tools.py         # video2db, notion2db, search_contexts
│   │   │   └── services/
│   │   │       ├── rag.py       # Bi-Encoder + Cross-Encoder RAG
│   │   │       └── vector_store.py  # Re-export
│   │   └── dialogue_summary/    # 대화 요약 에이전트
│   │       ├── graph.py
│   │       └── tools.py
│   ├── api/
│   │   ├── routes/
│   │   │   ├── video.py         # POST /api/v1/video/analyze
│   │   │   ├── chat.py          # POST /api/v1/chat
│   │   │   ├── notion.py        # Notion OAuth, 동기화, 페이지 생성
│   │   │   ├── dialogue_summary.py  # POST /api/v1/dialogue/summary
│   │   │   └── vector_store.py  # GET /api/v1/vector-store/stats
│   │   └── schemas/
│   │       ├── video.py         # VideoAnalysisRequest/Response
│   │       ├── chat.py          # ChatRequest/Response
│   │       ├── notion.py        # Notion 관련 스키마
│   │       └── dialogue_summary.py
│   ├── services/
│   │   ├── youtube.py           # yt-dlp, whisper.cpp, 자막 추출
│   │   ├── notion.py            # Notion API 래퍼
│   │   ├── notion_sync.py       # 백그라운드 노션 동기화
│   │   ├── vector_store.py      # ChromaDB 벡터 저장소
│   │   └── sync_status.py       # 동기화 상태 관리
│   ├── core/
│   │   └── config.py            # 환경 변수 설정
│   └── main.py                  # FastAPI 앱 팩토리
├── chroma_db/                   # ChromaDB 영구 저장소
└── pyproject.toml               # uv 의존성 관리
```

---

## 3. AI 에이전트 워크플로우 (구현 완료)

### 3.1 Video Analyst Agent

영상 URL을 받아 자막 추출, 요약, 키워드 추출을 수행합니다.

**워크플로우**:

```
[START] → extract_metadata → extract_transcript → generate_summary → [END]
```

**State 구조**:

```python
class VideoAnalystState(TypedDict):
    video_url: str
    video_id: str
    error: str | None
    metadata: dict | None           # title, channel, duration, thumbnail
    transcript_chunks: list[dict]   # [{text, start, end}, ...]
    full_transcript: str
    summary: dict | None            # {one_line_summary, sections: [{title, points, timestamp}]}
    keywords: list[str]             # Top 3 키워드
```

**자막 추출 전략**:

1. `youtube-transcript-api`로 공식 자막 시도 (ko, en 우선)
2. 실패 시 `yt-dlp`로 자동 자막 추출 (--write-auto-subs)
3. 자막 없으면 `yt-dlp`로 오디오 다운로드 → Whisper.cpp로 STT

### 3.2 Chatbot Agent

영상 컨텍스트와 노션 지식을 활용해 사용자 질문에 답변합니다.

**특징**:

- **RAG 검색**: `search_contexts()` 호출 → Bi-Encoder + Cross-Encoder 파이프라인
- **컨텍스트 결합**: 영상 자막 청크 + 노션 문서 청크
- **스트리밍 응답**: SSE 방식

**시스템 프롬프트 구조**:

```python
SYSTEM_PROMPT = """당신은 사용자의 Notion 지식과 현재 영상을 연결하는 AI 비서입니다.

## 현재 영상 정보
제목: {video_title}
채널: {video_channel}

## 영상 요약
{video_summary}

## 관련 컨텍스트 (영상 + 노션)
{search_results}

## 답변 지침
1. 질문이 영상 내용과 관련된 경우, 영상 요약과 자막을 참조하여 답변
2. 관련 타임스탬프를 포함
3. 노션 문서에서 찾은 관련 정보도 함께 제공
4. 한국어로 답변
"""
```

### 3.3 Librarian Agent (RAG Engine)

2단계 검색을 통해 관련 컨텍스트를 찾습니다.

**RAG 파이프라인**:

```
[Query] → Bi-Encoder (15개 후보) → Cross-Encoder (Re-rank) → Top 5 결과
          (all-MiniLM-L6-v2)       (ms-marco-MiniLM-L-6-v2)
```

**구현 코드** (`services/rag.py`):

```python
class RAG:
    def retrieve(self, query: str, video_id: str = None, top_k: int = 5):
        # 1. Bi-Encoder: 영상 + 노션 청크에서 후보 검색
        video_results = self.store.search_video_chunks(query, top_k=15)
        notion_results = self.store.search_notion_chunks(query, top_k=15)

        # 2. Cross-Encoder: Re-ranking
        pairs = [(query, doc) for doc in candidates]
        scores = self.cross_encoder.predict(pairs)

        # 3. Top K 반환
        return sorted(results, key=lambda x: x['rerank_score'], reverse=True)[:top_k]
```

### 3.4 Dialogue Summary Agent

채팅 히스토리를 요약하여 노션에 저장할 형태로 변환합니다.

---

## 4. 벡터 저장소 (VectorStore)

### 4.1 구조

ChromaDB PersistentClient 기반 벡터 저장소입니다.

**컬렉션**:

- `video_chunks`: 영상 자막 청크
- `notion_chunks`: 노션 문서 청크

**Metadata 설계**:

```python
# 영상 청크
{
    "video_id": "abc123",
    "video_title": "트랜스포머 강의",
    "video_channel": "AI Channel",
    "start": 120.5,
    "end": 180.0,
    "formatted_timestamp": "02:00",
    "timestamp_link": "https://youtu.be/abc123?t=120"
}

# 노션 청크
{
    "ndoc_id": "notion_page_id",
    "ndoc_title": "딥러닝 기초",
    "url": "https://notion.so/...",
    "chunk_index": 0
}
```

### 4.2 청킹 전략

**영상 자막**:

- 타임스탬프 기준 + 의미 단위 분할
- 약 30초~2분 단위 청크

**노션 문서** (`split_markdown`):

- 헤딩(H1, H2, H3) 기준 분할
- min_len: 200자, max_len: 900자
- 헤딩 없으면 단락 기준 분할
- 상위 헤딩을 prefix로 추가: `[상위헤딩] 내용...`

---

## 5. API 엔드포인트 (구현 완료)

### 5.1 영상 분석

| Method | Endpoint                | 설명                           |
| ------ | ----------------------- | ------------------------------ |
| `POST` | `/api/v1/video/analyze` | 영상 분석 (요약, 키워드, 자막) |

**Request/Response**:

```python
# Request
class VideoAnalysisRequest(BaseModel):
    url: str  # YouTube URL

# Response
class VideoAnalysisResponse(BaseModel):
    success: bool
    metadata: VideoMetadata | None  # video_id, title, channel, duration
    summary: VideoSummary | None    # one_line_summary, sections
    keywords: list[str]
    transcript_chunks: list[TranscriptChunk]
    error: str | None
```

### 5.2 채팅

| Method | Endpoint       | 설명                          |
| ------ | -------------- | ----------------------------- |
| `POST` | `/api/v1/chat` | RAG 기반 채팅 (스트리밍 지원) |

**Request/Response**:

```python
class ChatRequest(BaseModel):
    message: str
    video_context: VideoContext | None
    chat_history: list[ChatMessage]
    stream: bool = False

# stream=true: SSE 스트리밍
# data: {"content": "..."}\n\n
# 종료: data: [DONE]\n\n
```

### 5.3 노션 연동

| Method | Endpoint                               | 설명                             |
| ------ | -------------------------------------- | -------------------------------- |
| `GET`  | `/api/v1/notion/auth`                  | OAuth 인증 URL 반환              |
| `GET`  | `/api/v1/notion/callback`              | OAuth 콜백 처리                  |
| `POST` | `/api/v1/notion/search`                | 페이지 검색 (본문 포함)          |
| `POST` | `/api/v1/notion/search/metadata`       | 페이지 검색 (메타데이터만, 빠름) |
| `POST` | `/api/v1/notion/sync-pages`            | 선택한 페이지 벡터 DB 동기화     |
| `POST` | `/api/v1/notion/sync-all-pages`        | 전체 페이지 벡터 DB 동기화       |
| `GET`  | `/api/v1/notion/sync-status/{task_id}` | 동기화 진행 상태 조회            |
| `POST` | `/api/v1/notion/databases`             | 데이터베이스 목록 조회           |
| `POST` | `/api/v1/notion/databases/schema`      | DB 스키마(속성) 조회             |
| `POST` | `/api/v1/notion/pages`                 | 새 페이지 생성 (마크다운 → 블록) |

### 5.4 벡터 스토어 관리

| Method | Endpoint                             | 설명                |
| ------ | ------------------------------------ | ------------------- |
| `GET`  | `/api/v1/vector-store/stats`         | 청크 개수 통계      |
| `GET`  | `/api/v1/vector-store/notion-chunks` | 노션 청크 상세 조회 |
| `POST` | `/api/v1/vector-store/reset`         | 벡터 DB 초기화      |

### 5.5 대화 요약

| Method | Endpoint                   | 설명               |
| ------ | -------------------------- | ------------------ |
| `POST` | `/api/v1/dialogue/summary` | 대화 히스토리 요약 |

---

## 6. 환경 변수

### Server (.env)

```bash
OPENAI_API_KEY=sk-...
NOTION_CLIENT_ID=...
NOTION_CLIENT_SECRET=...
NOTION_REDIRECT_URI=http://localhost:8000/api/v1/notion/callback
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
FRONTEND_URL=http://localhost:3000
```

### Client (.env)

```bash
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

---

## 7. 실행 방법

### Server

```bash
cd server
uv sync               # 의존성 설치
uv run uvicorn app.main:app --reload  # http://127.0.0.1:8000
```

### Client

```bash
cd client
pnpm install          # 의존성 설치
pnpm run dev          # http://localhost:3000
```

---

## 8. 미구현 기능 (향후 계획)

- [ ] Schema Mapper Agent: 영상 정보 → Notion DB 속성 자동 매핑
- [ ] Notion Relation 연결: 관련 문서 자동 링크
- [ ] 증분 동기화: 변경된 페이지만 업데이트
- [ ] 사용자 인증/세션 관리
