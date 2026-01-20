# MindBridge Client (Frontend)

YouTube 영상 분석 및 Notion 연동 AI 챗봇 **MindBridge**의 웹 프론트엔드입니다.

## Project Overview

- YouTube URL 입력 및 영상 분석 결과 표시
- RAG 기반 AI 챗봇 (SSE 스트리밍)
- Notion OAuth 연동 및 페이지 선택
- 마크다운 렌더링 (코드 하이라이팅 포함)

## Tech Stack

| Category   | Technology                            |
| ---------- | ------------------------------------- |
| Framework  | Next.js 16 (App Router)               |
| UI Library | React 19 + React Compiler             |
| Styling    | TailwindCSS 4                         |
| State      | Zustand 5 (persist), TanStack Query 5 |
| Package    | pnpm                                  |

## Repository Structure

```text
client/
├── src/
│   ├── app/                    # App Router 페이지
│   │   ├── layout.js           # 루트 레이아웃 (QueryProvider)
│   │   └── page.js             # 메인 페이지
│   ├── components/             # React 컴포넌트
│   │   ├── video/              # 영상 관련 (UrlInput, VideoInfo)
│   │   ├── chat/               # 채팅 관련 (ChatWindow, ChatInput)
│   │   └── notion/             # Notion 관련
│   ├── hooks/                  # Custom React Hooks
│   │   ├── useVideoAnalysis.js
│   │   └── useChat.js
│   ├── stores/                 # Zustand 상태 관리
│   │   ├── analysisStore.js
│   │   └── chatStore.js
│   └── lib/                    # API/유틸리티
│       └── api.js
├── package.json
├── next.config.js
├── tailwind.config.js
└── README.md
```

## Getting Started

### Prerequisites

- Node.js 18+
- pnpm

### Install

```bash
pnpm install
```

## Run

```bash
pnpm run dev
```

**Local:**

`http://localhost:3000/`
