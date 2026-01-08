# Client (Frontend)

## Tech Stack

- Next.js (App Router)
- React
- TanStack Query
- TailwindCSS
- pnpm

## Repository Structure

```text
client/
  ├─ .gitignore
  ├─ README.md
  ├─ next.config.js
  ├─ package.json
  ├─ postcss.config.js
  ├─ tailwind.config.js
  └─ src/
     ├─ app/                     # App Router 구성
     │  ├─ globals.css           # 전역 스타일
     │  ├─ layout.js             # 루트 레이아웃
     │  └─ page.js               # 홈 페이지 UI
     ├─ components/              # UI 컴포넌트
     ├─ data/                    # 정적 데이터/목업
     ├─ hooks/                   # 커스텀 훅
     ├─ lib/                     # API/유틸리티
     └─ styles/                  # 추가 스타일 리소스
```

## Quickstart

### Install

```bash
pnpm install
```

### Environment Variables

`.env` 설정

```env
NEXT_PUBLIC_API_BASE_URL="..."
```

## Run

### Dev Server

```bash
pnpm run dev
```

**Local:**

```
http://localhost:3000/
```
