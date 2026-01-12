[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/fNIvjsmp)

# MindBridge

YouTube 영상과 Notion 문서를 연결하는 AI 기반 지식 관리 플랫폼

## 📌 Overview

MindBridge는 YouTube 영상의 내용을 분석하고, 사용자의 Notion 지식 베이스와 연결하여 더 깊은 인사이트를 제공하는 서비스입니다.

### 주요 기능

- **🎬 YouTube 영상 분석**: 자막 추출, 섹션별 요약, 키워드 추출
- **📚 Notion 통합**: OAuth 연결, 페이지 선택, 블록 단위 메타데이터 추적
- **💬 AI 챗봇**: 영상 내용과 Notion 문서를 참조하여 질문 응답 (출처 표시 포함)
- **🔍 스마트 검색**: 제목/내용 검색, 경량 메타데이터 로딩

### 아키텍처

```
┌─────────────────────────────────────────────────────────────┐
│                       MindBridge                            │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐          ┌──────────────┐                │
│  │   Client     │  ◄────►  │   Server     │                │
│  │   Next.js    │          │   FastAPI    │                │
│  └──────────────┘          └──────────────┘                │
│         │                         │                         │
│         │                         ├─► YouTube API           │
│         │                         ├─► Notion API            │
│         │                         └─► OpenAI API            │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## 🏗️ Structure

```
.
├── client/                 # Next.js 프론트엔드
│   ├── src/
│   │   ├── app/           # App Router 페이지
│   │   ├── components/    # React 컴포넌트
│   │   │   ├── chat/      # 챗봇 UI
│   │   │   ├── notion/    # Notion 연동 UI
│   │   │   └── video/     # 영상 분석 UI
│   │   ├── hooks/         # Custom React Hooks
│   │   ├── stores/        # Zustand 상태 관리
│   │   └── lib/           # API 클라이언트
│   └── README.md
│
├── server/                # FastAPI 백엔드
│   ├── app/
│   │   ├── agents/        # LangGraph AI 에이전트
│   │   │   ├── video_analyst/    # 영상 분석
│   │   │   └── chatbot/          # 대화형 AI
│   │   ├── api/
│   │   │   ├── routes/    # API 엔드포인트
│   │   │   └── schemas/   # Pydantic 스키마
│   │   ├── services/      # 비즈니스 로직
│   │   │   ├── youtube.py # YouTube 자막 추출
│   │   │   └── notion.py  # Notion API 통합
│   │   └── core/          # 설정 관리
│   └── README.md
│
├── doc/                   # 프로젝트 문서
└── TEST_RESULTS.md       # 테스트 결과 보고서
```

## 🚀 Getting Started

### Prerequisites

- **Node.js** 18+ (프론트엔드)
- **Python** 3.12+ (백엔드)
- **pnpm** (클라이언트 패키지 관리)
- **uv** (Python 패키지 관리)

### Workspace (VS Code) 사용 방법

팀원 간 동일한 개발 환경을 맞추기 위해 `insightube.code-workspace` 파일을 공유합니다.

```bash
# repo 루트에서 실행
code insightube.code-workspace
```

또는 VS Code에서 `File > Open Workspace from File...`로
`insightube.code-workspace`를 선택하세요.

### API Keys 필요

```bash
# OpenAI API
OPENAI_API_KEY=sk-...

# Notion OAuth (선택)
NOTION_CLIENT_ID=...
NOTION_CLIENT_SECRET=...
NOTION_REDIRECT_URI=http://localhost:3000/notion-callback
```

### Quick Start

#### 1. 클라이언트 실행

```bash
cd client
pnpm install
pnpm dev
```

➜ http://localhost:3000

#### 2. 서버 실행

```bash
cd server
uv sync
uv run uvicorn app.main:app --reload
```

➜ http://127.0.0.1:8000
➜ API Docs: http://127.0.0.1:8000/docs

자세한 설정은 각 디렉토리의 README를 참고하세요:
- [client/README.md](./client/README.md)
- [server/README.md](./server/README.md)

## 🎯 주요 기능 상세

### 1. YouTube 영상 분석

**자막 기반 분석:**
- 자동 자막 추출 (한국어/영어 우선)
- 섹션별 요약 생성
- 핵심 키워드 Top 3 추출

**API 엔드포인트:**
```http
POST /api/v1/video/analyze
Content-Type: application/json

{
  "url": "https://www.youtube.com/watch?v=VIDEO_ID"
}
```

### 2. Notion 통합

**페이지 선택 플로우:**
1. OAuth 연결 (온보딩)
2. 페이지 선택 (전체 불러오기 / 검색)
3. Content 가져오기 (선택 완료 시)

**블록 단위 메타데이터 추적:**
```json
{
  "block_id": "abc123",
  "section": "Introduction",
  "type": "paragraph",
  "text": "블록 내용...",
  "depth": 0,
  "url": "https://notion.so/page#abc123"
}
```

**API 엔드포인트:**
```http
# 경량 메타데이터만 (빠름)
POST /api/v1/notion/search/metadata

# 선택된 페이지의 content 가져오기
POST /api/v1/notion/pages/content
{
  "access_token": "...",
  "page_ids": ["page1", "page2"]
}
```

### 3. AI 챗봇 (출처 표시)

**컨텍스트 기반 대화:**
- 영상 자막 + 요약 참조
- Notion 문서 참조 (섹션별 구조화)
- **출처 URL 자동 표시**

**프롬프트 예시:**
```markdown
## 관련 Notion 문서

### [React 학습 노트](https://notion.so/react)

#### Hooks 개념
- useState는 상태 관리를 위한 Hook입니다.
  (출처: https://notion.so/react#block1)
```

**API 엔드포인트:**
```http
POST /api/v1/chat
Content-Type: application/json

{
  "message": "useState 사용법은?",
  "video_context": { ... },
  "chat_history": [ ... ],
  "stream": true
}
```

## 🔧 기술 스택

### Frontend
- **Framework**: Next.js 16 (App Router)
- **UI**: React 19, TailwindCSS 4
- **State**: Zustand (persist), TanStack Query 5
- **Build**: React Compiler (babel-plugin-react-compiler)

### Backend
- **Framework**: FastAPI
- **AI**: LangGraph 1.0.5, LangChain, OpenAI GPT-4o-mini
- **Integrations**: YouTube Transcript API, Notion API
- **Package**: uv (Python 3.12)

### Infrastructure
- **Monorepo**: Client + Server
- **CORS**: Configured for local development

## 📊 성능 최적화

### 페이지 로딩 최적화

**문제:** 전체 페이지를 불러올 때 모든 content를 재귀적으로 가져와 느림

**해결:**
1. **경량 메타데이터 API** (`/search/metadata`)
   - ID, 제목, URL만 가져오기
   - 10배 이상 빠름

2. **지연 로딩**
   - 페이지 선택 완료 시 content 가져오기
   - 필요한 페이지만 로드

### 토큰 제한 관리

**챗봇 프롬프트 최적화:**
- 섹션당 최대 3개 블록
- 최대 5개 섹션
- 블록당 200자 제한
- 총 프롬프트 크기 제어

## 🧪 테스트

### 자동화 테스트

```bash
# 백엔드 단위 테스트
cd server
uv run python test_content_blocks.py

# API 통합 테스트
uv run python test_api_integration.py
```

**테스트 커버리지:**
- ✅ ContentBlock 데이터 구조
- ✅ Notion 블록 메타데이터 수집
- ✅ 섹션 추적 로직
- ✅ 챗봇 프롬프트 생성
- ✅ API 응답 구조

결과: [TEST_RESULTS.md](./TEST_RESULTS.md)

### 수동 테스트

1. 백엔드 서버 실행
2. 프론트엔드 서버 실행
3. Notion OAuth 연결
4. 실제 페이지로 테스트
5. 챗봇에서 출처 확인

## 📖 추가 문서

- [벡터 DB 통합 가이드](./VECTOR_DB_INTEGRATION.md) - RAG 구현을 위한 메타데이터 활용
- [API 문서](./API_DOCUMENTATION.md) - 전체 API 레퍼런스
- [테스트 결과](./TEST_RESULTS.md) - 자동화 테스트 보고서

## 🤝 Contributing

### 브랜치 전략
- `main`: 프로덕션 브랜치
- `feature/*`: 기능 개발 브랜치

### 현재 진행 중
- `feature/agent-video-summarizing`: Notion 통합 + 블록 메타데이터

### 커밋 컨벤션
```
feat: 새 기능 추가
fix: 버그 수정
docs: 문서 수정
refactor: 코드 리팩토링
test: 테스트 추가
```

## 📝 License

This project is licensed under the MIT License.

## 👥 Team

AI Camp 4th - Team Insightube
