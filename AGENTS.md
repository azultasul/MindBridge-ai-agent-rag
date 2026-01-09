# Repository Guidelines

## Project Structure & Module Organization
- `client/`: Next.js App Router frontend (`src/app`, `src/components`, `src/hooks`, `src/lib`).
- `server/`: FastAPI backend (`app/api`, `app/services`, `app/agents`, `app/core`).
- `doc/`: product and development specs.
- `CLAUDE.md`, `client/CLAUDE.md`, `server/CLAUDE.md`: agent and repo notes.

## Build, Test, and Development Commands
Run these from the matching directory.
- Client install: `pnpm install`
- Client dev server: `pnpm dev` (http://localhost:3000)
- Client build/start: `pnpm build`, `pnpm start`
- Client lint: `pnpm lint`
- Server install: `uv sync` (after `uv init` if the venv is not created)
- Server dev API: `uv run uvicorn app.main:app --reload`
- Server smoke check: `curl -X POST "http://127.0.0.1:8000/sample/query" -H "Content-Type: application/json" -d '{"query":"hello"}'`

## Coding Style & Naming Conventions
- JavaScript/React: 2-space indentation, ES modules, component names in `PascalCase`, hooks named `useSomething` in `client/src/hooks`.
- Python: 4-space indentation, `snake_case` for functions and modules, FastAPI routes in `server/app/api/routes`.
- Linting: `eslint` is configured for the client; keep changes lint-clean.

## Testing Guidelines
- No formal test framework is configured yet.
- Ad-hoc scripts exist under `server/` (for example `server/test.py`, `server/test_multiagent.py`). Run them directly when needed: `python test.py`.
- When adding tests, place them near the relevant app (`client/` or `server/`) and use descriptive filenames.

## Commit & Pull Request Guidelines
- Commit messages are short and use a prefix pattern seen in history, e.g. `Add: ...` or `sample: ...`.
- Prefer an imperative summary and include a scope when helpful (e.g. `Add: chat agent routing`).
- PRs should include a concise summary, linked issue (if any), run steps, and UI screenshots for frontend changes.

## Security & Configuration Tips
- Copy from `client/.env.example` and `server/.env.example`; do not commit secrets.
- Client expects `NEXT_PUBLIC_API_BASE_URL`; server expects `OPENAI_API_KEY`.
