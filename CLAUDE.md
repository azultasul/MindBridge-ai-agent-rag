# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

MindBridge is a YouTube video knowledge extraction service with personalized Notion RAG integration. It uses a "Context-Aware Storage" approach to map extracted knowledge to appropriate locations within a user's existing Notion knowledge graph.

## Development Commands

### Client (Next.js)

```bash
cd client
pnpm install          # Install dependencies
pnpm run dev          # Start dev server at http://localhost:3000
pnpm run build        # Production build
pnpm run lint         # Run ESLint
```

### Server (FastAPI)

```bash
cd server
uv sync               # Install dependencies
uv run uvicorn app.main:app --reload  # Start API server at http://127.0.0.1:8000
```

API documentation available at http://127.0.0.1:8000/docs (Swagger UI)

## Architecture

### Monorepo Structure

- `client/` - Next.js 16 frontend (App Router, React 19, TailwindCSS 4, TanStack Query)
- `server/` - FastAPI backend with LangGraph-based AI agents
- `doc/` - Project specifications (PRD, development specs, UI/UX flows)

### Backend Architecture (server/)

The server follows a layered architecture:

```
app/
├── agents/          # LangGraph agent definitions (graphs, tools, state)
├── api/
│   ├── routes/      # FastAPI endpoint handlers
│   └── schemas/     # Pydantic request/response models
├── core/            # Configuration and settings (pydantic-settings)
├── services/        # Business logic and orchestration
└── main.py          # FastAPI app factory with CORS middleware
```

**LangGraph Pattern**: Agents are defined as StateGraph workflows in `agents/*/graph.py`. The pattern uses:
- `AgentState` TypedDict for shared state
- Compiled graphs cached with `@lru_cache`
- Tool nodes for external integrations

### Frontend Architecture (client/)

```
src/
├── app/             # Next.js App Router pages and layouts
├── components/      # React components (includes QueryClientProvider setup)
├── hooks/           # Custom React hooks (TanStack Query wrappers)
└── lib/             # API utilities and helpers
```

**API Pattern**: API calls use fetch via `lib/api.js`, wrapped in TanStack Query hooks in `hooks/`.

## Environment Variables

### Client (.env)
```
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

### Server (.env)
```
OPENAI_API_KEY=sk-...
TAVILY_API_KEY=...
CORS_ORIGINS=http://localhost:3000
```

## Key Technologies

- **Python 3.12** (managed with uv)
- **LangGraph/LangChain** for AI agent orchestration
- **pnpm** for client package management
- **React 19** with React Compiler (babel-plugin-react-compiler)
