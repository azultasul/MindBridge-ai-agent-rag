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
      6. AI와 대화하며 영상 및 연동된 노션 문서에 대한 질의 응답<br/>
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
      &nbsp;&nbsp;&nbsp;1-b. 노션을 선택한 경우 키워드와 관련된 문서 리스트 출력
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

## 기술적 구현 포인트

### 1. YouTube 자막 수집 안정화

- `yt-dlp`로 수동/자동 자막 다운로드를 우선 시도합니다.
- 자막을 가져오지 못하면 로컬 Whisper(`pywhispercpp`) 기반 STT로 폴백합니다.
- 자막 유무에 따라 분석 성공률이 크게 흔들리지 않도록 설계했습니다.

### 2. LangGraph 기반 5단계 영상 분석 파이프라인

- `URL 검증 → 메타데이터 조회 → 자막 추출 → 통합 분석 → 벡터 저장` 흐름으로 구성했습니다.
- 각 단계를 분리해 에러 지점을 추적하기 쉽게 만들었고, 프론트에서도 동일한 단계로 진행 상태를 표시합니다.
- 요약, 키워드, 핵심 개념, 핵심 순간은 한 번의 분석 단계에서 통합 생성합니다.

### 3. 영상 + Notion 통합 RAG

- 영상 자막과 Notion 문서를 각각 벡터화해 ChromaDB에 저장합니다.
- 사용자 질문 시 영상 구간과 Notion 문서를 함께 검색해 답변 컨텍스트를 구성합니다.
- 단순 영상 요약이 아니라, 개인 지식베이스와 연결된 질의응답 경험을 목표로 했습니다.

### 4. Notion OAuth 및 백그라운드 동기화

- Notion OAuth 완료 후 페이지 동기화를 백그라운드 작업으로 분리했습니다.
- 동기화 진행률을 추적해 UI에서 현재 상태를 확인할 수 있도록 구성했습니다.
- Notion 페이지는 블록 구조를 유지한 채 청킹해 출처 추적이 가능한 검색 결과를 만들도록 설계했습니다.

## Tech Stack

| Layer    | Technology                                        |
| -------- | ------------------------------------------------- |
| Client   | Next.js 16, React 19, TailwindCSS 4, Zustand      |
| Server   | FastAPI, LangGraph, LangChain, OpenAI GPT-4o-mini |
| Database | ChromaDB (Vector Store)                           |
| External | yt-dlp, Whisper.cpp, Notion API                   |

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

## System Flow

1. 사용자가 Notion을 연결하면 OAuth 완료 후 문서 동기화가 백그라운드에서 시작됩니다.
2. 동기화된 Notion 페이지는 블록 구조를 유지한 채 청크 단위로 분할되어 벡터 DB에 저장됩니다.
3. 사용자가 YouTube URL을 입력하면 영상 메타데이터와 자막을 수집합니다.
4. 수집한 자막을 기반으로 요약, 키워드, 핵심 개념을 생성하고 자막 청크를 벡터 DB에 저장합니다.
5. 채팅 시에는 영상 자막과 Notion 문서를 함께 검색해 답변 컨텍스트를 구성합니다.

## 주요 설계 결정

### 1. 분석 결과를 한 번에 생성하도록 통합

- 요약, 키워드, 개념, 핵심 구간을 여러 번 호출하지 않고 한 번의 분석 단계에서 생성하도록 구성했습니다.
- 호출 수를 줄여 응답 시간과 비용을 함께 관리하려는 의도가 있었습니다.

### 2. 벡터 저장소를 영상 / Notion으로 분리

- 영상 자막과 Notion 문서는 데이터 성격이 달라 컬렉션을 분리했습니다.
- 저장 구조를 분리해 검색 전략과 후처리를 다르게 가져갈 수 있게 했습니다.

### 3. Notion 문서는 구조를 살려 청킹

- Notion 페이지는 단순 평문이 아니라 heading, block metadata를 활용해 문맥이 유지되도록 분할했습니다.
- 이후 검색 결과에서 더 읽기 쉬운 문맥과 출처 링크를 제공할 수 있도록 설계했습니다.

### 4. 긴 작업은 백그라운드로 분리

- Notion 전체 동기화나 영상 분석처럼 시간이 오래 걸리는 작업은 즉시 완료를 가정하지 않았습니다.
- 사용자에게 진행 상태를 보여줄 수 있도록 백그라운드 작업과 상태 추적 구조를 분리했습니다.

## 한계 및 개선 방향

- 현재 검색은 임베딩 기반 검색 중심이며, 후처리 리랭킹은 더 고도화할 여지가 있습니다.
- 장시간 작업에 대한 자동화 테스트와 CI는 아직 충분히 갖춰지지 않았습니다.
- 대규모 Notion 워크스페이스에 대해서는 동기화 성능 최적화가 추가로 필요합니다.
- 인증 토큰 저장 방식과 운영 환경 보안 구성은 프로토타입 이후 별도 보강이 필요합니다.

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
# Server
OPENAI_API_KEY=sk-...
NOTION_CLIENT_ID=...
NOTION_CLIENT_SECRET=...
NOTION_REDIRECT_URI=http://localhost:8000/api/v1/notion/callback
FRONTEND_URL=http://localhost:3000
CORS_ORIGINS=http://localhost:3000

# Optional
YOUTUBE_COOKIES_PATH=

# Client
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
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

모든 팀원이 기획, 디자인, 개발 전 과정에 함께 참여했습니다.

| 이름 | 중점 기여 영역 |
| ---- | -------------- |
| 김주형([@runefor](https://github.com/runefor)) | 영상 분석 AI 파이프라인 구축 |
| 유다솔([@azultasul](https://github.com/azultasul)) | 프론트 사용자 흐름 구현, 챗봇 응답 및 대화 요약 |
| 홍서연([@syeonnnnn](https://github.com/syeonnnnn)) | 벡터 DB 기반 통합 RAG 검색 |
