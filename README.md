[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/fNIvjsmp)

## Repository Structure

```text
server/
  ├─ .python-version
  ├─ .venv/
  ├─ README.md
  ├─ ai_agent_backend.egg-info/
  ├─ app/
  │  ├─ agents/                  # LangGraph/LLM 구성, 프롬프트 등
  │  ├─ api/                     # 엔드포인트 레이어(요청/응답만) - api/v1/routes
  │  ├─ core/                    # 설정/로깅/환경 로드
  │  ├─ deps/                    # 의존성 주입(인증, 클라이언트 등)
  │  ├─ services/                # 비즈니스 로직/오케스트레이션
  │  ├─ schemas/                 # Pydantic 모델
  │  └─ utils/                   # 공용 유틸
  ├─ main.py                     # FastAPI 앱 생성, 라우터 등록
  ├─ pyproject.toml
  └─ uv.lock
```

## Quickstart

### Install

```bash
uv init
uv sync
```

### Environment Variables

`.env` 설정

```env
OPENAI_API_KEY="sk-.."
```

## Run

### API Server (FastAPI)

```bash
uv run uvicorn app.main:app --reload
```

**API check:**

```bash
curl -X POST "http://127.0.0.1:8000/sample/query" \
  -H "Content-Type: application/json" \
  -d '{"query":"hello"}'
```

**Swagger UI:**

```
http://127.0.0.1:8000/docs
```
