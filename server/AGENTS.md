# Repository Guidelines (Server)

## Project Structure & Module Organization
- `server/app/main.py`: FastAPI app factory and router wiring.
- `server/app/api/routes/`: HTTP endpoints for chat, video, and sample APIs.
- `server/app/api/schemas/`: Pydantic request/response models.
- `server/app/services/`: domain services (YouTube handling, sample logic).
- `server/app/agents/`: LangGraph agents (chatbot, video_analyst, sample_* graphs/tools).
- `server/app/core/`: configuration and environment loading.
- `server/app/utils/`: shared helpers.

## Build, Test, and Development Commands
Run from `server/`.
- Create/sync env: `uv init`, then `uv sync`
- Dev API server: `uv run uvicorn app.main:app --reload`
- API smoke test:
  `curl -X POST "http://127.0.0.1:8000/sample/query" -H "Content-Type: application/json" -d '{"query":"hello"}'`

## Coding Style & Naming Conventions
- Indentation: 4 spaces; `snake_case` for functions and modules.
- Pydantic models live in `server/app/api/schemas`.
- Route handlers should stay thin and delegate to `server/app/services`.
- Agent graphs and tools stay under `server/app/agents/<agent_name>/`.

## Testing Guidelines
- No formal test framework is configured yet.
- Ad-hoc scripts exist: `server/test.py`, `server/test_multiagent.py`.
- If you add tests, prefer `pytest` and document the command here.

## Configuration & Security
- Configure `.env` from `server/.env.example`.
- Required env: `OPENAI_API_KEY`; optional `CORS_ORIGINS` (comma-separated).
- Do not commit secrets or local `.env` files.

## Commit & Pull Request Guidelines
- Commit prefixes observed in history include `Add:` and `sample:`; keep messages short.
- PRs should include a summary, linked issue (if any), and reproduction steps for API changes.
