# MindBridge

YouTube 영상에서 지식을 추출하고 사용자의 Notion 지식 그래프와 연결하는 AI 기반 지식 관리 플랫폼입니다.

## Project Overview

MindBridge는 YouTube 영상의 내용을 분석하고, 사용자의 Notion 지식 베이스와 연결하여 더 깊은 인사이트를 제공하는 서비스입니다.

### 주요 기능

- **YouTube 영상 분석**: 자막 추출, 섹션별 요약, 키워드 추출
- **Notion 통합**: OAuth 연결, 페이지 동기화, 벡터 검색, 요약 내용 저장
- **AI 챗봇**: RAG 기반 질문 응답 (SSE 스트리밍, 출처 표시)
- **스마트 검색**: 영상 + Notion 문서 통합 검색

### README

client/server 상세 설명은 각 디렉토리의 README를 참고하세요:

- [client/README.md](./client/README.md)
- [server/README.md](./server/README.md)

## Tech Stack

| Layer    | Technology                                        |
| -------- | ------------------------------------------------- |
| Client   | Next.js 16, React 19, TailwindCSS 4, Zustand      |
| Server   | FastAPI, LangGraph, LangChain, OpenAI GPT-4o-mini |
| Database | ChromaDB (Vector Store)                           |
| External | YouTube Transcript API, Notion API                |

## Architecture

```mermaid
flowchart LR
    subgraph Client["Client (Next.js)"]
        A[React App]
    end

    subgraph Server["Server (FastAPI)"]
        B[API Routes]
        C[LangGraph Agents]
        D[Services]
    end

    subgraph External["External APIs"]
        E[YouTube API]
        F[Notion API]
        G[OpenAI API]
    end

    A --> B
    B --> C
    C --> D
    D --> E
    D --> F
    D --> G
```

## Repository Structure

```text
.
├── client/                 # Next.js 프론트엔드
│   └── README.md           # 클라이언트 상세 문서
├── server/                 # FastAPI 백엔드
│   └── README.md           # 서버 상세 문서
├── doc/                    # 프로젝트 문서
└── README.md
```

## Getting Started

### Prerequisites

- **Node.js** 18+
- **Python** 3.12+
- **pnpm** (클라이언트)
- **uv** (서버)

### Environment Variables

루트에 `.env` 파일을 생성하거나, 각 디렉토리에 개별 설정하세요.

```env
# Required
OPENAI_API_KEY=sk-...

# Notion OAuth
NOTION_CLIENT_ID=...
NOTION_CLIENT_SECRET=...
NOTION_REDIRECT_URI=http://localhost:3000/notion/callback

# CORS
CORS_ORIGINS=http://localhost:3000
```

### Quick Start

```bash
# 1. 클라이언트 실행
cd client
pnpm install && pnpm dev
# → http://localhost:3000

# 2. 서버 실행 (새 터미널)
cd server
uv sync && uv run uvicorn app.main:app --reload
# → http://127.0.0.1:8000
# → API Docs: http://127.0.0.1:8000/docs
```

### VS Code Workspace

```bash
code mindbridge.code-workspace
```

## Branch Strategy

| Branch                       | 용도                 |
| ---------------------------- | -------------------- |
| `main`                       | 프로덕션             |
| `dev`                        | 개발 통합            |
| `baseline`                   | 초기 세팅 스냅샷     |
| `feature/agent-{에이전트명}` | 에이전트 개발        |
| `feature/func-{기능명}`      | 기능 개발            |
| `feature/uiux`               | 클라이언트 화면 개발 |

## Team

AI Camp 4th - Team MindBridge
