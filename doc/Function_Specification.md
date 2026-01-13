# MindBridge 기능 명세서 (Updated)

문서 버전: v2.0
작성 기준: 현재 구현된 코드 기반

## 1. 시스템 흐름도 (Sequence Logic)

전체 기능은 사용자의 행동에 따라 4단계의 순차적 흐름을 가집니다.

```
1. [Onboarding] Notion OAuth 연동 → 페이지 선택 → 벡터 DB 동기화
2. [Trigger] YouTube URL 입력
3. [Analysis] 영상 분석 (자막 추출 → 요약 → 키워드)
4. [Interaction] RAG 기반 채팅 (영상 + 노션 컨텍스트)
5. [Save] 노션에 요약/대화 저장 (선택)
```

---

## 2. 상세 기능 명세 (구현 완료)

### F-01. Notion 연동 및 동기화

사용자의 Notion 워크스페이스를 연결하고 페이지를 벡터 DB에 동기화합니다.

| **항목** | **상세 로직** |
| --- | --- |
| **Input** | Notion OAuth 인증 |
| **Process** | 1. **OAuth 인증**: `/api/v1/notion/auth` → Notion 로그인 → 콜백으로 access_token 수신<br>2. **페이지 로드**: `/api/v1/notion/search/metadata`로 전체 페이지 목록 조회 (최대 50개)<br>3. **벡터 DB 동기화**: `/api/v1/notion/sync-all-pages`로 백그라운드 동기화 시작<br>4. **청킹**: 마크다운 헤딩 기준 분할 (min: 200자, max: 900자)<br>5. **임베딩**: sentence-transformers로 벡터화 → ChromaDB 저장 |
| **Output** | 벡터 DB에 노션 청크 저장 완료 |

**동기화 진행 상태**:
- `/api/v1/notion/sync-status/{task_id}`로 실시간 조회
- 프론트엔드 상단에 진행률 표시 (`GlobalSyncIndicator`)

### F-02. 영상 데이터 수집 및 전처리 (Video Ingestion)

| **항목** | **상세 로직** |
| --- | --- |
| **Input** | YouTube URL (String) |
| **Validation** | 정규식 검증: `youtube.com`, `youtu.be`, `shorts` 도메인 확인 |
| **Process** | 1. **메타데이터 추출**: yt-dlp로 제목, 채널명, 길이, 썸네일 추출<br>2. **자막 추출**:<br>&nbsp;&nbsp;- Case A: youtube-transcript-api로 공식/자동 자막 (ko, en 우선)<br>&nbsp;&nbsp;- Case B: 실패 시 yt-dlp --write-auto-subs<br>&nbsp;&nbsp;- Case C: 자막 없으면 yt-dlp 오디오 다운로드 → Whisper.cpp STT<br>3. **청킹**: 타임스탬프 기준 분할 (30초~2분 단위) |
| **Output** | `VideoMetadata`, `TranscriptChunk[]` |

**구현 위치**: `app/services/youtube.py`, `app/agents/video_analyst/`

### F-03. 지능형 요약 및 분석 (Analysis Agent)

| **항목** | **상세 로직** |
| --- | --- |
| **Input** | 전체 자막 텍스트 |
| **Process** | 1. **섹션 분할**: LLM이 논리적 흐름이 바뀌는 지점 감지<br>2. **챕터별 요약**: 각 섹션마다 소제목 + 핵심 포인트 (Bullet points)<br>3. **키워드 추출**: 영상 내용 기반 Top 3 키워드<br>4. **한 줄 요약**: 전체 내용 1문장 압축 |
| **Output** | `VideoSummary { one_line_summary, sections[] }`, `keywords[]` |

**프롬프트 예시**:
```
당신은 유튜브 영상 분석 전문가입니다.
1. 전체 내용을 한 문장으로 요약하세요.
2. 논리적 흐름이 바뀌는 지점을 기준으로 섹션을 나누세요.
3. 각 섹션은 '타임스탬프 - 소제목 - 핵심 포인트' 형식으로 출력하세요.
4. 핵심 키워드 3개를 추출하세요.
```

### F-04. RAG 기반 컨텍스트 검색 (Librarian Agent)

영상 내용과 노션 지식을 통합 검색합니다.

| **항목** | **상세 로직** |
| --- | --- |
| **Input** | 사용자 질문 (Query) |
| **Process** | 1. **Bi-Encoder 검색**: <br>&nbsp;&nbsp;- video_chunks에서 유사 청크 15개<br>&nbsp;&nbsp;- notion_chunks에서 유사 청크 15개<br>2. **Cross-Encoder Re-ranking**:<br>&nbsp;&nbsp;- 30개 후보를 ms-marco 모델로 재점수화<br>&nbsp;&nbsp;- 점수 기준 정렬<br>3. **Top K 반환**: 상위 5개 컨텍스트 |
| **Output** | `SearchResult[] { document, score, rerank_score, source_type, metadata }` |

**구현 위치**: `app/agents/agent_librarian/services/rag.py`

### F-05. RAG 기반 채팅 (Chatbot Agent)

| **항목** | **상세 로직** |
| --- | --- |
| **Input** | 사용자 메시지, 영상 컨텍스트, 채팅 히스토리 |
| **Process** | 1. **컨텍스트 검색**: `search_contexts()` 호출<br>2. **프롬프트 구성**: 영상 요약 + RAG 결과 + 히스토리<br>3. **응답 생성**: GPT-4o-mini 스트리밍 |
| **Output** | 스트리밍 응답 (SSE) |

**응답 포맷**:
- 영상 관련 질문: 타임스탬프 링크 포함
- 노션 관련 질문: 출처 문서 제목 표시
- 무관한 질문: "영상/노션에서 관련 내용을 찾지 못했습니다"

### F-06. 대화 요약 (Dialogue Summary Agent)

| **항목** | **상세 로직** |
| --- | --- |
| **Input** | 채팅 히스토리 |
| **Process** | 1. 대화 내용 분석<br>2. 주제별 그룹화<br>3. 마크다운 형식 요약 생성 |
| **Output** | 노션 저장용 마크다운 문서 |

### F-07. 노션 페이지 생성

| **항목** | **상세 로직** |
| --- | --- |
| **Input** | 제목, 마크다운 본문, 대상 DB ID |
| **Process** | 1. 마크다운 → Notion 블록 변환<br>2. `pages.create` API 호출<br>3. 새 페이지 즉시 벡터 DB에 추가 |
| **Output** | 생성된 페이지 URL |

---

## 3. 데이터 구조 명세

### 3.1 영상 분석 결과

```typescript
interface VideoAnalysisResult {
  success: boolean;
  metadata: {
    video_id: string;
    title: string;
    channel: string;
    duration: number;
    thumbnail_url: string;
    published_at: string;
  };
  summary: {
    one_line_summary: string;
    sections: Array<{
      title: string;
      timestamp: string;
      points: string[];
    }>;
  };
  keywords: string[];
  transcript_chunks: Array<{
    text: string;
    start: number;
    end: number;
  }>;
}
```

### 3.2 RAG 검색 결과

```typescript
interface SearchResult {
  id: string;
  document: string;
  score: number;           // Bi-Encoder 점수
  rerank_score: number;    // Cross-Encoder 점수
  source_type: 'video' | 'notion';
  metadata: {
    // video
    video_id?: string;
    video_title?: string;
    formatted_timestamp?: string;
    timestamp_link?: string;
    // notion
    ndoc_id?: string;
    ndoc_title?: string;
    url?: string;
  };
}
```

### 3.3 노션 동기화 상태

```typescript
interface SyncStatus {
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress: number;  // 완료된 페이지 수
  total: number;     // 전체 페이지 수
  error?: string;
}
```

---

## 4. 예외 처리

| **상황** | **에러 코드** | **처리 시나리오** |
| --- | --- | --- |
| **유효하지 않은 URL** | `ERR_INVALID_URL` | "유효한 유튜브 링크가 아닙니다." 토스트 메시지 |
| **자막 추출 실패** | `ERR_TRANSCRIPT_FAILED` | Whisper STT로 폴백, 실패 시 에러 메시지 |
| **노션 인증 만료** | `ERR_NOTION_AUTH` | 재인증 유도 |
| **동기화 실패** | `ERR_SYNC_FAILED` | 부분 성공한 페이지까지 저장, 실패 목록 표시 |
| **API Rate Limit** | `ERR_RATE_LIMIT` | 지수 백오프 재시도 |
| **벡터 DB 오류** | `ERR_VECTOR_STORE` | 에러 로그 + 사용자에게 재시도 안내 |

---

## 5. UI/UX 요구사항

### 5.1 스트리밍 UI
- **단계별 로딩**: "자막 추출 중..." → "요약 생성 중..." → "완료"
- **채팅 스트리밍**: 한 글자씩 타자 치듯 생성 (ChatGPT 스타일)

### 5.2 동기화 진행률
- **화면 상단 고정**: 진행률 바 + 현재/전체 페이지 수
- **완료 시**: 토스트 메시지 + 자동 숨김

### 5.3 검색 결과 표시
- **출처 구분**: 영상 (타임스탬프 링크) vs 노션 (페이지 링크)
- **유사도 점수**: 선택적 표시 (디버그 모드)

### 5.4 타임스탬프 클릭
- 요약/채팅 응답의 타임스탬프 클릭 시 → 영상 해당 시점으로 이동

---

## 6. 성능 지표

| **항목** | **목표** | **현재 상태** |
| --- | --- | --- |
| 영상 분석 시간 (10분 영상) | < 30초 | ✅ 달성 |
| RAG 검색 시간 | < 500ms | ✅ 달성 |
| 채팅 첫 토큰 응답 | < 1초 | ✅ 달성 |
| 노션 동기화 (페이지당) | < 2초 | ✅ 달성 |
| 노션 동기화 성공률 | > 90% | ✅ 25/25 (100%) |

---

## 7. 현재 벡터 DB 상태

| **컬렉션** | **청크 수** | **문서 수** |
| --- | --- | --- |
| video_chunks | 1 | 1 |
| notion_chunks | 137 | 25 |
