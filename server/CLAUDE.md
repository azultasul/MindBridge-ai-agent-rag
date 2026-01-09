# Server 구현 가이드

## 개발 환경

- **Python**: 3.12
- **프레임워크**: FastAPI
- **AI 오케스트레이션**: LangGraph 1.0.5
- **패키지 관리**: uv

### 실행 명령어

```bash
uv sync                                    # 의존성 설치
uv run uvicorn app.main:app --reload       # 개발 서버 실행 (http://127.0.0.1:8000)
uv run pytest                              # 테스트 실행
```

### API 문서

- Swagger UI: http://127.0.0.1:8000/docs

---

## 현재 구현된 구조

```
app/
├── agents/
│   ├── video_analyst/       # 영상 분석 에이전트 (구현 완료)
│   │   ├── __init__.py
│   │   ├── graph.py         # LangGraph 워크플로우
│   │   ├── tools.py         # 자막 추출, 요약 도구
│   │   └── prompts.py       # 프롬프트 템플릿
│   ├── chatbot/             # 대화 에이전트 (구현 완료)
│   │   ├── __init__.py
│   │   ├── graph.py         # 스트리밍 채팅 로직
│   │   └── prompts.py       # 시스템 프롬프트
│   └── sample_*/            # 샘플 에이전트 (참고용)
├── api/
│   ├── routes/
│   │   ├── video.py         # POST /api/v1/video/analyze
│   │   └── chat.py          # POST /api/v1/chat
│   └── schemas/
│       ├── video.py         # VideoAnalysisRequest/Response
│       └── chat.py          # ChatRequest/Response
├── services/
│   └── youtube.py           # YouTube 자막 추출 서비스
├── core/
│   └── config.py            # 환경 변수 설정
└── main.py                  # FastAPI 앱 팩토리
```

---

## 환경 변수

```bash
# .env
OPENAI_API_KEY=sk-...
TAVILY_API_KEY=tvly-...      # (선택) 웹 검색용
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

---

## Agent 1: Video Analyst (영상 분석) - 구현 완료

### 역할

YouTube 영상에서 자막을 추출하고, 섹션별로 요약 및 키워드 3개를 추출한다.

### 파일 구조

```
agents/video_analyst/
├── __init__.py
├── graph.py      # LangGraph StateGraph 정의
├── tools.py      # 자막 추출, 요약 도구
└── prompts.py    # 프롬프트 템플릿
```

### 상태 정의 (`graph.py`)

```python
class VideoAnalystState(TypedDict):
    video_url: str
    video_id: str
    error: str | None
    metadata: dict | None
    transcript_chunks: list[dict]
    full_transcript: str
    summary: dict | None
    keywords: list[str]
```

### 핵심 로직

1. **자막 추출** (`services/youtube.py`)
   - `youtube-transcript-api` 사용 (v1.x 인스턴스 기반 API)
   - 한국어/영어 자막 우선, 없으면 사용 가능한 언어 사용

```python
from youtube_transcript_api import YouTubeTranscriptApi

def get_transcript(video_id: str) -> list[TranscriptSegment]:
    ytt_api = YouTubeTranscriptApi()
    raw_transcript = ytt_api.fetch(video_id, languages=["ko", "en"])
    return [TranscriptSegment(...) for segment in raw_transcript]
```

2. **요약 생성** (`tools.py`)
   - GPT-4o-mini 사용
   - 섹션별 소제목 + 핵심 포인트 (Bullet points)
   - JSON 형식 출력

3. **키워드 추출**
   - 영상 내용 기반 Top 3 키워드

### API 엔드포인트

**POST /api/v1/video/analyze**

```python
# Request
class VideoAnalysisRequest(BaseModel):
    url: str  # YouTube URL

# Response
class VideoAnalysisResponse(BaseModel):
    success: bool
    metadata: VideoMetadata | None
    summary: VideoSummary | None
    keywords: list[str]
    transcript_chunks: list[TranscriptChunk]
    error: str | None

class VideoMetadata(BaseModel):
    video_id: str
    title: str
    channel: str
    duration: int
    thumbnail_url: str
    published_at: str

class VideoSummary(BaseModel):
    one_line_summary: str
    sections: list[SummarySection]

class TranscriptChunk(BaseModel):
    text: str
    start: float
    duration: float
```

---

## Agent 2: Chatbot (대화) - 구현 완료

### 역할

영상 내용(요약, 자막)을 참조하여 사용자 질문에 스트리밍 방식으로 답변한다.

### 파일 구조

```
agents/chatbot/
├── __init__.py
├── graph.py      # 스트리밍 채팅 로직
└── prompts.py    # 시스템 프롬프트
```

### 시스템 프롬프트 (`prompts.py`)

```python
SYSTEM_PROMPT = """당신은 사용자의 Notion 지식과 현재 영상을 연결하는 AI 비서입니다.

## 현재 영상 정보
제목: {video_title}
채널: {video_channel}

## 영상 요약
{video_summary}

## 영상 자막 (타임스탬프 포함)
{transcript}

{related_docs_section}

## 답변 지침
1. 질문이 영상 내용과 관련된 경우, 영상 요약과 자막을 참조하여 답변하세요.
2. 답변에 관련 타임스탬프를 포함하면 사용자가 해당 부분을 찾기 쉽습니다.
3. 영상에 없는 내용은 추측하지 말고 "영상에서 다루지 않은 내용입니다"라고 말하세요.
4. 한국어로 답변하세요.
"""
```

### 스트리밍 응답 (`graph.py`)

```python
async def stream_chat(
    message: str,
    video_context: dict | None,
    chat_history: list[dict],
) -> AsyncIterator[str]:
    llm = ChatOpenAI(model="gpt-4o-mini", streaming=True)

    # 시스템 메시지 구성
    system_message = build_system_message(video_context)
    messages = [SystemMessage(content=system_message)]

    # 대화 히스토리 추가
    for msg in chat_history:
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        else:
            messages.append(AIMessage(content=msg["content"]))

    messages.append(HumanMessage(content=message))

    # 스트리밍 응답
    async for chunk in llm.astream(messages):
        if chunk.content:
            yield chunk.content
```

### API 엔드포인트

**POST /api/v1/chat**

```python
# Request
class ChatRequest(BaseModel):
    message: str
    video_context: VideoContext | None
    chat_history: list[ChatMessage]
    stream: bool = False

class VideoContext(BaseModel):
    video_title: str
    video_channel: str
    video_summary: str
    transcript: str
    related_docs: list[dict]

# Response (stream=false)
class ChatResponse(BaseModel):
    success: bool
    message: str
    error: str | None

# Response (stream=true)
# SSE 스트리밍: data: {"content": "..."}\n\n
# 종료: data: [DONE]\n\n
```

---

## 미구현 기능 (예정)

### Librarian (RAG 검색)

- Pinecone 벡터 DB 연동
- 사용자 Notion 문서 검색
- LLM 기반 Re-ranking

### Schema Mapper (스키마 매핑)

- Notion DB 스키마 조회
- 영상 정보 → Notion 속성 매핑

### Writer (노션 저장)

- Notion 페이지 생성
- Toggle 블록으로 요약 저장

### Notion OAuth

- 사용자 인증 플로우
- access_token 관리

---

## 테스트

```bash
# 전체 테스트
uv run pytest

# 특정 테스트
uv run pytest tests/api/test_video.py -v
```

### Swagger UI에서 테스트

1. http://127.0.0.1:8000/docs 접속
2. `/api/v1/video/analyze` 엔드포인트 선택
3. "Try it out" 클릭
4. Request body에 YouTube URL 입력:
   ```json
   {
     "url": "https://www.youtube.com/watch?v=VIDEO_ID"
   }
   ```
5. "Execute" 클릭
