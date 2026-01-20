# MindBridge Server (Backend)

YouTube 영상에서 지식을 추출하고 사용자의 Notion 지식 그래프와 연결하는 **MindBridge**의 AI 백엔드 서버입니다.

## Project Overview

- YouTube 영상 자막 추출 및 섹션별 요약/키워드 생성
- ChromaDB 기반 벡터 검색 (영상 자막 + Notion 문서)
- RAG 파이프라인을 통한 맥락 기반 채팅
- Notion OAuth 연동 및 문서 동기화
- LangGraph 기반 멀티 에이전트 오케스트레이션

## Tech Stack

| Category         | Technology                               |
| ---------------- | ---------------------------------------- |
| Runtime          | Python 3.12                              |
| Framework        | FastAPI, Uvicorn                         |
| AI Orchestration | LangGraph, LangChain, OpenAI GPT-4o-mini |
| VectorDB         | ChromaDB (Persistent)                    |
| Embedding        | OpenAI text-embedding-3-small            |
| Integrations     | Notion API, YouTube Transcript API       |
| Package Manager  | uv                                       |

## Repository Structure

```text
server/
├── app/
│   ├── agents/                         # LangGraph AI Agents
│   │   ├── video_analyst/              # 영상 분석 Agent
│   │   ├── chatbot/                    # RAG 기반 대화 Agent
│   │   ├── agent_librarian/            # 문서 검색/추천 Agent
│   │   ├── dialogue_summary/           # 대화 요약 Agent
│   │   └── shared/                     # 공유 유틸리티
│   ├── api/
│   │   ├── routes/                     # API 엔드포인트
│   │   │   ├── video.py                # 영상 분석 API
│   │   │   ├── chat.py                 # 채팅 API
│   │   │   ├── notion.py               # Notion 연동 API
│   │   │   ├── vector_store.py         # 벡터 DB 관리 API
│   │   │   └── dialogue_summary.py     # 대화 요약 API
│   │   └── schemas/                    # Pydantic 스키마
│   ├── services/                       # 비즈니스 로직
│   │   ├── vector_store.py             # ChromaDB 벡터 저장소
│   │   ├── youtube.py                  # YouTube 자막 추출
│   │   └── notion.py                   # Notion API 클라이언트
│   └── core/
│       └── config.py                   # 환경 변수 설정
├── chroma_db/                          # ChromaDB 영구 저장소
├── pyproject.toml
├── uv.lock
└── README.md
```

## Architecture

```mermaid
flowchart LR
    subgraph Client
        A[Client Request]
    end

    subgraph FastAPI["FastAPI Server"]
        B1["/api/v1/video"]
        B2["/api/v1/chat"]
        B3["/api/v1/notion"]
        B4["/api/v1/vector-store"]
        B1 ~~~ B2 ~~~ B3 ~~~ B4
    end

    subgraph Agents["LangGraph Agents"]
        C1["VideoAnalyst<br/>(분석/요약)"]
        C2["Chatbot<br/>(RAG 채팅)"]
        C3["Librarian<br/>(문서 검색)"]
        C4["Summary<br/>(대화 요약)"]
        C1 ~~~ C2 ~~~ C3 ~~~ C4
    end

    subgraph Services["Services Layer"]
        D1["VectorStore<br/>(ChromaDB)"]
        D2["YouTube<br/>(Transcript)"]
        D3["Notion<br/>(API)"]
        D1 ~~~ D2 ~~~ D3
    end

    Client --> FastAPI
    FastAPI --> Agents
    Agents --> Services
```

## Quickstart

### Prerequisites

- Python 3.12+
- uv (권장)

### Install

```bash
uv sync
```

### Environment Variables

`.env` 파일을 생성하고 아래 값을 설정하세요.

```env
OPENAI_API_KEY=sk-...
NOTION_CLIENT_ID=...                # Notion OAuth
NOTION_CLIENT_SECRET=...            # Notion OAuth
NOTION_REDIRECT_URI=http://localhost:3000/notion/callback
CORS_ORIGINS=http://localhost:3000
```

### Install

```bash
uv sync
```

## Run

### API Server (FastAPI)

```bash
uv run uvicorn app.main:app --reload
```

**Swagger UI:**

```
http://127.0.0.1:8000/docs
```

## Configuration

### Agents

| Agent            | 위치                       | 역할                         |
| ---------------- | -------------------------- | ---------------------------- |
| video_analyst    | `agents/video_analyst/`    | 영상 자막 추출, 요약, 키워드 |
| chatbot          | `agents/chatbot/`          | RAG 기반 스트리밍 채팅       |
| agent_librarian  | `agents/agent_librarian/`  | 벡터 검색, 노션 문서 추천    |
| dialogue_summary | `agents/dialogue_summary/` | 대화 내용 요약               |

### Vector Store

- 저장 경로: `server/chroma_db/`
- 컬렉션: `video_chunks`, `notion_chunks`
- 임베딩: OpenAI `text-embedding-3-small`

## API Reference

### Video (`/api/v1/video`)

| Method | Path                    | Summary                          |
| ------ | ----------------------- | -------------------------------- |
| POST   | `/analyze`              | YouTube 영상 분석 (요약, 키워드) |
| GET    | `/{video_id}/recommend` | 영상 기반 노션 문서 추천         |

### Chat (`/api/v1/chat`)

| Method | Path | Summary                           |
| ------ | ---- | --------------------------------- |
| POST   | `/`  | RAG 기반 채팅 (SSE 스트리밍 지원) |

### Notion (`/api/v1/notion`)

| Method | Path                     | Summary                    |
| ------ | ------------------------ | -------------------------- |
| GET    | `/auth`                  | OAuth 인증 URL 반환        |
| GET    | `/login`                 | OAuth 로그인 리다이렉트    |
| GET    | `/callback`              | OAuth 콜백 처리            |
| POST   | `/search`                | 노션 페이지 검색           |
| POST   | `/search/metadata`       | 메타데이터 기반 검색       |
| POST   | `/search/content`        | 컨텐츠 기반 검색           |
| POST   | `/pages/content`         | 페이지 컨텐츠 조회         |
| POST   | `/databases`             | 데이터베이스 목록 조회     |
| POST   | `/databases/schema`      | 데이터베이스 스키마 조회   |
| POST   | `/pages`                 | 페이지 생성                |
| POST   | `/sync-pages`            | 선택 페이지 벡터 DB 동기화 |
| POST   | `/sync-all-pages`        | 전체 페이지 벡터 DB 동기화 |
| GET    | `/sync-status/{task_id}` | 동기화 작업 상태 조회      |

### Vector Store (`/api/v1/vector-store`)

| Method | Path             | Summary             |
| ------ | ---------------- | ------------------- |
| GET    | `/stats`         | 벡터 DB 통계 조회   |
| GET    | `/notion-chunks` | 노션 청크 상세 조회 |
| POST   | `/reset`         | 벡터 DB 초기화      |

### Dialogue Summary (`/api/v1/dialogue-summary`)

| Method | Path         | Summary        |
| ------ | ------------ | -------------- |
| POST   | `/summarize` | 대화 내용 요약 |

자세한 Request/Response 스키마는 Swagger UI (`/docs`)에서 확인하세요.
