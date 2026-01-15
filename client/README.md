# Client (Frontend)

## Tech Stack

- **Libraries**: React 19
- **Framework**: Next.js 16 (App Router)
- **Package**: pnpm
- **UI**: TailwindCSS 4
- **State**: Zustand (persist), TanStack Query 5
- **Build**: React Compiler (babel-plugin-react-compiler)

## Repository Structure

```text
client/
├── src/
│   ├── app/           # App Router 페이지
│   ├── components/    # React 컴포넌트
│   ├── hooks/         # Custom React Hooks
│   ├── stores/        # Zustand 상태 관리
│   └── lib/           # API/유틸리티
├── .gitignore
├── next.config.js
├── package.json
├── postcss.config.js
├── tailwind.config.js
└── README.md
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
