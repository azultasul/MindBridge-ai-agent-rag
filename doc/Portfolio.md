# MindBridge - AI Agent Engineer Portfolio

## 프로젝트 한눈에 보기

| 항목 | 내용 |
|------|------|
| **프로젝트명** | MindBridge |
| **핵심 가치** | "저장을 넘어선 지식의 통합" - YouTube 영상 지식을 Notion 지식 그래프와 연결 |
| **개발 기간** | 2025.01.08 ~ 2025.01.14 (1주) |
| **역할** | AI 에이전트 설계 및 구현, RAG 파이프라인 개발 |
| **기술 스택** | LangGraph, LangChain, FastAPI, ChromaDB, OpenAI GPT-4o-mini |

---

## 1. 해결한 문제

### 기존 문제점

| 문제 | 설명 |
|------|------|
| **Context Switching** | 영상 학습 중 노션을 켜고 메모하는 과정에서 학습 흐름 끊김 |
| **Low Recall** | 과거에 유사한 내용을 정리했음에도 새 영상 시청 시 중복 기록 |
| **검색 한계** | 노션의 키워드 검색은 의미 기반 검색을 지원하지 않음 |

### 솔루션

- **Zero-friction 분석**: URL 입력만으로 자막 추출 → 요약 → 키워드 추출 자동화
- **RAG 통합 검색**: 영상 내용 + Notion 지식을 벡터 DB에서 통합 검색
- **Context-Aware Storage**: 새 지식을 기존 지식 그래프에 자동 연결

---

## 2. Multi-Agent 아키텍처

4개의 독립적인 LangGraph 에이전트가 각자의 책임을 수행하며 협업합니다.

```
┌─────────────────────────────────────────────────────────────────────┐
│                        FastAPI (Orchestration Layer)                │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────────┐    ┌──────────────────┐                      │
│  │  Video Analyst   │    │     Chatbot      │                      │
│  │  ─────────────   │    │  ─────────────   │                      │
│  │  YouTube 분석    │    │  RAG 기반 대화   │                      │
│  │  파이프라인      │    │  스트리밍 응답   │                      │
│  └────────┬─────────┘    └────────┬─────────┘                      │
│           │                       │                                 │
│           ▼                       ▼                                 │
│  ┌────────────────────────────────────────────┐                    │
│  │              Librarian                      │                    │
│  │  ──────────────────────────────────────    │                    │
│  │  벡터 DB 관리 | RAG 검색 | 문서 추천       │                    │
│  └────────────────────────────────────────────┘                    │
│           ▲                                                         │
│           │                                                         │
│  ┌────────┴─────────┐                                              │
│  │ Dialogue Summary │                                              │
│  │  ─────────────   │                                              │
│  │  대화 요약 생성  │                                              │
│  └──────────────────┘                                              │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### 에이전트별 상세

| 에이전트 | 역할 | StateGraph 패턴 | 핵심 특징 |
|----------|------|-----------------|-----------|
| **Video Analyst** | YouTube 영상 분석 | 순차 파이프라인 + 조건부 에러 처리 | 단일 LLM 호출 최적화 |
| **Librarian** | 벡터 DB 관리, RAG | 조건부 진입점 (Router Pattern) | 4가지 액션 제공 |
| **Chatbot** | RAG 기반 Q&A | 함수 기반 (단순 구조) | SSE 스트리밍 |
| **Dialogue Summary** | 대화 요약 | 순차 StateGraph | Notion 블록 변환 |

---

## 3. LangGraph 설계 패턴

### 3.1 Video Analyst - 순차 파이프라인

```
validate_url → fetch_metadata → fetch_transcript → analyze_content → store_vectors
     │              │                │                   │
     ▼              ▼                ▼                   ▼
    END            END              END                 END
   (에러)         (에러)           (에러)              (에러)
```

**설계 포인트**:
- 각 노드에서 에러 발생 시 즉시 END로 종료 (fail-fast)
- `analyze_content`에서 요약, 키워드, 개념, 핵심순간을 **1회 LLM 호출**로 처리
- 자막 추출 3단계 폴백: youtube-transcript-api → yt-dlp → Whisper.cpp

### 3.2 Librarian - 조건부 진입점 (Router Pattern)

```
                    ┌─────────────────┐
                    │   route_action  │
                    │  (진입점 라우터) │
                    └────────┬────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
        ▼                    ▼                    ▼
   ┌─────────┐        ┌───────────┐       ┌──────────────┐
   │video2db │        │ notion2db │       │recommend_docs│
   └────┬────┘        └─────┬─────┘       └──────┬───────┘
        │                   │                    │
        ▼                   ▼                    ▼
       END                 END                  END
```

**설계 포인트**:
- `action` 파라미터로 실행할 노드 결정
- 각 액션이 독립적으로 실행되어 재사용성 극대화
- 다른 에이전트(Video Analyst, Chatbot)에서 호출하는 **유틸리티 에이전트**

### 3.3 그래프 캐싱

```python
@lru_cache(maxsize=1)
def get_graph():
    return build_graph()  # 컴파일된 그래프 캐싱
```

모든 에이전트에서 동일 패턴 적용 → 재컴파일 비용 제거

---

## 4. RAG 파이프라인

### 4.1 이중 소스 통합 검색

```
┌─────────────────────────────────────────────────────────┐
│                       사용자 질문                          │
└─────────────────────────┬───────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────┐
│              Bi-Encoder 검색 (OpenAI Embeddings)         │
├──────────────────────────┬──────────────────────────────┤
│     video_chunks         │      notion_chunks           │
│       (영상 자막)          │        (노션 문서)             │
│         Top 10           │          Top 10              │
└──────────────────────────┴──────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────┐
│                통합 정렬 → Top K 반환                      │
│          source_type: "video" | "notion" 구분            │
└─────────────────────────────────────────────────────────┘
```

### 4.2 마크다운 청킹 알고리즘

노션 문서를 벡터 DB에 저장하기 위한 커스텀 청킹 전략:

```python
def split_markdown(md: str, min_len=200, max_len=900) -> list[str]:
    """
    H1 기준 분할 + 컨텍스트 유지 청킹

    특징:
    - H1에서만 분할 (H2, H3은 같은 청크에 포함)
    - 최소 길이 미만 → 다음 청크와 병합
    - 최대 길이 초과 → 추가 분할
    - [상위 헤딩] prefix 추가로 컨텍스트 유지
    """
```

**예시**:
```
입력: "# 섹션A\n내용A\n## 소섹션\n내용B\n# 섹션C\n내용C"

출력: [
    "[섹션A] 섹션A\n## 소섹션\n내용B",  # H2도 같은 청크에 포함
    "섹션C\n내용C"
]
```

### 4.3 문서 추천 - 2단계 필터링

```
1단계: 키워드 기반 필터링
       영상 키워드로 노션 문서 후보 선별 (Top 10)

2단계: 유사도 리랭킹
       영상 청크 vs 후보 노션 청크 비교
       총점 기준 정렬 → Top K 반환
```

---

## 5. 기술적 하이라이트

### 5.1 단일 LLM 호출 최적화

영상 분석 시 4가지 작업을 1회 호출로 처리:

```python
def analyze_video_combined(transcript: str, metadata: dict) -> dict:
    """
    1회 LLM 호출로 다음을 모두 생성:
    - 섹션별 요약 (타임스탬프 포함)
    - 키워드 3개
    - 핵심 개념
    - 핵심 순간
    """
```

**이점**: API 비용 절감 + 응답 시간 단축 (4회 → 1회)

### 5.2 비동기 스트리밍

```python
async def stream_chatbot(message: str, context: dict):
    llm = get_llm(streaming=True)
    async for chunk in llm.astream(messages):
        yield chunk.content  # SSE로 클라이언트에 전송
```

### 5.3 싱글톤 + 지연 초기화

```python
class VectorStore:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @property
    def embedding_model(self):
        if self._embedding_model is None:
            self._embedding_model = OpenAIEmbeddings(...)  # 첫 사용 시 로드
        return self._embedding_model
```

**이점**: 메모리 효율 + 여러 에이전트에서 동일 인스턴스 공유

### 5.4 자막 추출 폴백 전략

```
1순위: youtube-transcript-api (정식/자동 자막)
    ↓ 실패
2순위: yt-dlp --write-auto-subs (자동 자막 파일)
    ↓ 실패
3순위: Whisper.cpp (오디오 STT)
```

---

## 6. 기술 스택

| 영역 | 기술 | 선택 이유 |
|------|------|-----------|
| **Agent Framework** | LangGraph 1.0.5 | StateGraph 기반 워크플로우, 조건부 분기 지원 |
| **LLM** | GPT-4o-mini | 비용 효율 + 한국어 지원 + 충분한 성능 |
| **Embedding** | text-embedding-3-small | 1536차원, 다국어 지원 |
| **Vector DB** | ChromaDB (Persistent) | 로컬 저장, 빠른 프로토타이핑 |
| **Backend** | FastAPI | 비동기, SSE 스트리밍, 자동 문서화 |
| **Frontend** | Next.js 16, React 19 | App Router, Server Components |

---

## 7. 성과 지표

| 지표 | 목표 | 달성 |
|------|------|------|
| 영상 분석 성공률 | > 95% | **100%** |
| RAG 검색 정확도 (Top 5) | > 80% | **85%+** |
| 평균 응답 속도 | < 2초 | **1.5초** |
| Notion 동기화 성공률 | > 90% | **100%** (25/25 페이지) |

---

## 8. 핵심 코드 위치

### 에이전트 정의
| 파일 | 설명 |
|------|------|
| `server/app/agents/video_analyst/graph.py` | 영상 분석 StateGraph |
| `server/app/agents/librarian/graph.py` | Router Pattern 구현 |
| `server/app/agents/chatbot/graph.py` | RAG 챗봇 (함수 기반) |
| `server/app/agents/dialogue_summary/graph.py` | 대화 요약 StateGraph |

### 핵심 로직
| 파일 | 설명 |
|------|------|
| `server/app/agents/video_analyst/tools.py` | 단일 LLM 호출 최적화 |
| `server/app/agents/librarian/tools.py` | 마크다운 청킹 알고리즘 |
| `server/app/agents/librarian/services/rag.py` | RAG 검색 파이프라인 |
| `server/app/services/vector_store.py` | ChromaDB 싱글톤 관리 |

---

## 9. 아키텍처 결정 사항

| 결정 | 이유 |
|------|------|
| **중앙 Orchestrator 없음** | API 레이어에서 직접 에이전트 호출 → 단순성 유지 |
| **Librarian을 유틸리티 에이전트로** | 벡터 DB 관련 기능을 한 곳에 집중 → 재사용성 |
| **Chatbot은 StateGraph 미사용** | 단순 구조에서 오버헤드 제거 → 응답 속도 개선 |
| **분리된 컬렉션 + 통합 검색** | source_type으로 출처 구분 → 투명한 RAG |

---

## 10. 개선 가능 영역

| 영역 | 현재 | 개선 방향 |
|------|------|-----------|
| **리랭킹** | Bi-Encoder만 사용 | Cross-Encoder 추가 (ms-marco-MiniLM) |
| **캐싱** | 그래프만 캐싱 | 임베딩 결과 캐싱 추가 |
| **모니터링** | 없음 | LangSmith 트레이싱 연동 |
| **멀티 LLM** | GPT-4o-mini만 | Claude 등 fallback 추가 |

---

## 연락처

- **GitHub**: [@azultasul](https://github.com/azultasul)
- **프로젝트 Repository**: [MindBridge](https://github.com/azultasul/MindBridge)
