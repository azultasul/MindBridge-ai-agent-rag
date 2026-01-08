# MindBridge v2.0 개발 명세서

## 1. 프로젝트 개요 및 아키텍처

- **프로젝트명**: MindBridge (Web Service)
- **목표**: YouTube 영상 지식 추출 및 개인화된 Notion RAG 연동 서비스
- **핵심 가치**: Context-Aware Storage (단순 저장이 아닌, 기존 지식 그래프 내 적절한 위치에 매핑)

### 1.1 시스템 아키텍처 (High-Level)

코드 스니펫

```markdown
[Client: Next.js] <--> [API Gateway: FastAPI] <--> [Orchestrator: LangGraph]
                                      |
                       ---------------------------------
                       |               |               |
                 [Video Service] [Notion Service] [Vector Store]
                 (YT/Whisper)    (Official API)   (Pinecone)
```

### 1.2 기술 스택 선정

| **구분** | **기술 스택** | **선정 사유** |
| --- | --- | --- |
| **Frontend** | Next.js 14 (App Router), TailwindCSS, Zustand | 빠른 UI 렌더링, SEO, 상태 관리 용이성 |
| **Backend** | Python 3.11+, FastAPI | 비동기 처리 우수, LangChain/Graph와의 호환성 최상 |
| **AI Framework** | **LangGraph**, LangChain | 순환형 에이전트 흐름 제어, State 관리 용이 (Stateful) |
| **LLM** | GPT-4o (Reasoning), GPT-4o-mini (Summary) | 복잡한 스키마 매핑(4o)과 단순 요약(mini)의 비용 효율화 |
| **Database** | PostgreSQL (User/Auth), **Pinecone** (Vector) | 관계형 데이터와 벡터 데이터의 분리 관리 |
| **Integration** | Notion API, YouTube Data API v3, OpenAI Whisper | 안정적인 외부 데이터 수집 |

---

## 2. AI 에이전트 워크플로우 (LangGraph Design)

이 프로젝트의 핵심인 "Stateful Architecture"를 구현하기 위한 LangGraph 설계입니다.

### 2.1 Shared State (Graph State)

모든 노드(에이전트)가 공유하는 데이터 구조입니다.

```python
class AgentState(TypedDict):
    video_url: str
    video_metadata: dict  # title, channel, duration
    transcript_chunks: List[Document] # time-stamped chunks
    summary: str
    keywords: List[str] # Top 3-5 keywords
    retrieved_docs: List[Document] # RAG result from Notion
    user_query: str # Chat input
    chat_history: List[BaseMessage]
    notion_schema: dict # User's target DB structure
    mapped_data: dict # Final JSON for Notion insertion
    next_step: str # Conditional routing key
```

### 2.2 노드(Nodes) 상세 명세

각 에이전트는 하나의 노드로 동작합니다.

**1. Video Analyst Node (`analyst`)**

- **Input**: `video_url`
- **Process**:
    1. `youtube-transcript-api`로 자막 추출 시도.
    2. 실패 시 `yt-dlp`로 오디오 다운로드 -> OpenAI Whisper API로 STT 수행.
    3. LLM(GPT-4o-mini)을 사용하여 **챕터별 요약** 및 **핵심 키워드 3개** 추출.
- **Output**: `transcript_chunks`, `summary`, `keywords` 업데이트.

**2. Librarian Node (`librarian`) - RAG Engine**

- **Input**: `keywords`, `summary`
- **Process**:
    1. **Hybrid Search**: 키워드 매칭(BM25 또는 Metadata filtering) + 의미 기반 검색(Cosine Similarity) 수행.
    2. Pinecone에서 사용자의 Notion 페이지 중 가장 유사한 Top 10 검색.
    3. **Re-ranking**: 검색된 문서가 현재 영상과 실제 맥락이 닿아있는지 LLM이 2차 검증하여 Top 3 선정.
- **Output**: `retrieved_docs` 업데이트.

**3. Chat Node (`chatbot`)**

- **Input**: `user_query`, `transcript_chunks`, `retrieved_docs`
- **Process**:
    1. System Prompt: "당신은 사용자의 Notion 지식과 현재 영상을 연결하는 비서입니다."
    2. Context: 영상 요약본 + 검색된 Notion 문서.
    3. 답변 생성.
- **Output**: `chat_history` 업데이트.

**4. Schema Mapper Node (`schema_mapper`) - Key Feature**

- **Input**: `summary`, `notion_schema` (미리 로드된 DB 속성 정보)
- **Process**:
    1. 사용자가 지정한 Notion DB의 속성(Select, Multi-select, Date, URL 등)을 조회.
    2. 영상 정보를 해당 스키마 규격에 맞는 JSON으로 변환.
    3. 예: 영상의 'IT' 키워드 -> Notion DB의 'Category' 속성 중 'Tech' 옵션 선택.
- **Output**: `mapped_data` 생성.

**5. Notion Writer Node (`writer`)**

- **Input**: `mapped_data`
- **Process**:
    1. Notion API (`pages.create` or `pages.update`) 호출.
    2. 기존 문서와 Relation 연결 (`relation_id` 매핑).
- **Output**: 성공 여부 반환.

---

## 3. 데이터베이스 및 API 명세

### 3.1 Notion 데이터 동기화 전략 (Vector DB)

사용자의 노션 데이터를 "어떻게 최신 상태로 유지하는가"가 관건입니다.

- **초기 적재 (Full Indexing)**: 사용자가 연동한 DB의 모든 페이지를 로드 -> 청킹(Chunking) -> 임베딩 -> Pinecone 저장.
- **Metadata 설계**:JSON
    
    ```json
    {
      "page_id": "notion_uuid",
      "title": "Page Title",
      "last_edited": "2026-01-08T...",
      "tags": ["LLM", "Study"],
      "url": "notion_permalink"
    }
    ```
    

### 3.2 주요 API Endpoints (FastAPI)

| **Method** | **Endpoint** | **설명** | **Request Body** | **Response** |
| --- | --- | --- | --- | --- |
| `POST` | `/api/v1/agent/analyze` | 영상 분석 요청 | `{url: string}` | `{summary, keywords, related_docs}` (Stream) |
| `POST` | `/api/v1/agent/chat` | 에이전트 대화 | `{message: string, thread_id: string}` | `{answer}` (Stream) |
| `POST` | `/api/v1/notion/sync` | 노션 DB 벡터화 | `{db_id: string}` | `{status: "queued"}` |
| `GET` | `/api/v1/notion/schema` | DB 속성 조회 | `{db_id: string}` | `{schema: dict}` |
| `POST` | `/api/v1/notion/save` | 최종 저장 | `{mapped_data: dict}` | `{page_url: string}` |

---

## 4. 상세 기능 로직 (Deep Dive)

### 4.1 타임스탬프 기반 챕터 요약 로직

단순 통요약이 아닌, Notion의 Toggle 기능을 활용하기 위한 구조화된 요약입니다.

- **Prompting Strategy**:
    
    > "제공된 자막을 분석하여 논리적 흐름이 바뀌는 지점을 기준으로 섹션을 나누세요. 각 섹션은 '타임스탬프 - 소제목 - 핵심 내용(Bullet points)' 형식으로 출력하세요."
    > 

### 4.2 스키마 매핑 (Schema Mapping) 프롬프트 예시

- **Input**:
    
    ```json
    영상 정보: {title: "LLM 강좌", date: "2026-01-08", tag: "AI"}
    ```
    
    - Notion Schema:JSON
        
        ```json
        {"Status": {"type": "select", "options": ["To Do", "Reading", "Done"]},
         "Category": {"type": "multi_select", "options": ["Dev", "Life", "Finance"]}}
        ```
        
- **LLM Task**: "영상 정보를 바탕으로 위 Schema에 맞는 JSON을 생성해. 없는 옵션은 만들지 말고 가장 유사한 것을 골라."
- **Output**:JSON
    
    ```json
    {"Status": "To Do", "Category": ["Dev"]}
    ```
    

---

## 5. UI/UX 요구사항 (Frontend)

### 5.1 레이아웃 (Split View)

- **좌측 (Chat & Interaction)**:
    - 유튜브 링크 입력창.
    - 영상 분석 결과 (요약, 키워드).
    - 채팅 인터페이스 (스트리밍 응답).
- **우측 (Knowledge Preview)**:
    - **"Video Context"**: 현재 영상 요약.
    - **"Related Notes"**: Notion에서 검색된 문서 카드 리스트 (클릭 시 해당 노션 페이지로 이동).
    - **"Draft Preview"**: Notion에 저장되기 전, 매핑된 데이터 미리보기 및 수정(Edit) 기능.

---

## 6. 개발 로드맵 및 우선순위

1. **Phase 1 (MVP) - 핵심 엔진**:
    - FastAPI + LangChain 셋업.
    - 유튜브 자막 추출 및 요약(Analyst Agent).
    - Notion API 연동 (읽기/쓰기).
2. **Phase 2 - RAG & Vector**:
    - Pinecone 연동 및 노션 데이터 임베딩.
    - Librarian Agent (검색 로직) 구현.
3. **Phase 3 - Agent Orchestration**:
    - LangGraph로 흐름 제어 (분석 -> 검색 -> 매핑 -> 저장).
    - 스키마 매핑 에이전트 고도화.
4. **Phase 4 - Frontend & Deployment**:
    - Next.js UI 연동.
    - 스트리밍 응답(StreamingResponse) 처리.

---

### AI 엔지니어링 관점의 제언 (Next Step)

이 명세서는 **LangGraph**를 활용한 에이전트 오케스트레이션이 가장 중요한 부분입니다. 특히 `SchemaMapper` 에이전트가 얼마나 똑똑하게 사용자의 DB 구조를 이해하고 매핑하느냐가 UX의 핵심이 될 것입니다.

**제가 바로 도와드릴 수 있는 다음 단계는 무엇인가요?**

1. 이 명세서의 핵심인 **LangGraph의 `StateGraph` 정의 코드(Python)**를 작성해 드릴까요?
2. Notion API에서 받아온 복잡한 DB 스키마를 LLM이 이해하기 쉽게 **축소(Flatten)하는 전처리 함수**를 먼저 짜드릴까요?
3. `Video Analyst` 에이전트를 위한 **Whisper API + YouTube API 연동 파이썬 스크립트** 초안을 작성해 드릴까요?