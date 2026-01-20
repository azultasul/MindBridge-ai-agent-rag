# MindBridge

YouTube 영상에서 지식을 추출하고 사용자의 Notion 지식 그래프와 연결하는 AI 기반 지식 관리 플랫폼입니다.

## Project Overview

MindBridge는 YouTube 영상의 내용을 분석하고, 사용자의 Notion 지식 베이스와 연결하여 AI 챗봇과 대화를 통해 더 깊은 인사이트를 제공하는 서비스입니다.

### 주요 기능

- **YouTube 영상 분석**: 자막 추출, 섹션별 요약, 키워드 추출
- **Notion 통합**: OAuth 연결, 페이지 동기화, 벡터 검색, 요약 내용 저장
- **AI 챗봇**: RAG 기반 질문 응답 (SSE 스트리밍, 출처 표시)
- **스마트 검색**: 영상 + Notion 문서 통합 검색

### README

client/server 상세 설명은 각 디렉토리의 README를 참고하세요:

- [client/README.md](./client/README.md)
- [server/README.md](./server/README.md)

## 서비스 화면

<table>
  <tr>
    <td width="50%">
      <img src="./doc/images/1.jpg" width="100%" />
    </td>
    <td width="50%" style="font-size: 13.5px;">
      <b>노션 워크스페이스 연동</b><br/><br/>
      개인이 선택한 노션 워크스페이스 연동
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="./doc/images/2.jpg" width="100%" />
    </td>
    <td width="50%" style="font-size: 13.5px;">
      <b>메인 화면</b><br/><br/>
      1. 유튜브 영상 URL 입력창<br/>
      2. 노션 동기화 진행 확인
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="./doc/images/3.jpg" width="100%" />
    </td>
    <td width="50%" style="font-size: 13.5px;">
      <b>영상 분석 화면</b><br/><br/>
      1. 사용자가 URL을 입력한 유튜브 영상 재생<br/>
      2. 영상 요약 문서 제공<br/>
      &nbsp;&nbsp;&nbsp;2-a. 타임스탬프를 클릭하여 해당 내용을 언급하는 영상의 위치로 이동<br/>
      &nbsp;&nbsp;&nbsp;2-b. 영상 요약 문서를 개인의 노션 데이터베이스에 저장<br/>
      3. 클릭 시 유튜브 URL 입력 화면으로 이동<br/>
      4. 노션 연동 확인<br/>
      5. 영상의 핵심 키워드 제공<br/>
      6. AI와 대화를 통해 영상 및 연동된 노션 문서에 대한 질의 응답<br/>
      &nbsp;&nbsp;&nbsp;6-a. 영상에 대한 대답 시 영상의 타임스탬프 제공<br/>
      &nbsp;&nbsp;&nbsp;6-b. 사용자 질문과 관련된 노션 문서가 있으면 추천<br/>
      &nbsp;&nbsp;&nbsp;6-c. AI와 사용자의 대화를 문서로 정리하여 노션 데이터베이스에 저장
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="./doc/images/4.jpg" width="100%" />
    </td>
    <td width="50%" style="font-size: 13.5px;">
      <b>키워드 검색</b><br/><br/>
      1. 영상의 핵심 키워드 클릭 시 사용자에게 영상 또는 노션 중 선택할 수 있도록 선택지 제공<br/>
      &nbsp;&nbsp;&nbsp;1-a. 영상을 선택한 경우 내용 설명과 함께 타임스탬프 제공<br/>
      &nbsp;&nbsp;&nbsp;1-b. 노션을 선택한 경우 키워드와 관련된 문서의 리스트 출력
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="./doc/images/5.jpg" width="100%" />
    </td>
    <td width="50%" style="font-size: 13.5px;">
      <b>노션 저장</b><br/><br/>
      노션 데이터베이스에 문서 저장 시 <br/>사용자가 지정한 스키마에 맞춰 데이터를 추가 입력하여 저장
    </td>
  </tr>
</table>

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

**작업 기간**: 2025.01.08 ~ 2025.01.14 (1주)

| 역할             | 담당                                                                                                                                               |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| 기획/디자인/개발 | 김주형([@runefor](https://github.com/runefor)), 유다솔([@azultasul](https://github.com/azultasul)), 홍서연([@syeonnnnn](https://github.com/syeonnnnn)) |
