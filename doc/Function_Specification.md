# MindBridge 기능 명세서 (Functional Specification)

문서 버전: v1.0

작성 기준: PRD v2.0 & Tech Spec v1.0

## 1. 시스템 흐름도 (Sequence Logic)

전체 기능은 사용자의 행동에 따라 4단계의 순차적 흐름(Sequential Flow)을 가집니다.

1. **Trigger**: 유튜브 URL 입력
2. **Analysis**: 영상 분석 & 기존 노션 지식 검색 (RAG)
3. **Mapping**: 노션 DB 스키마에 맞춘 데이터 구조화 (Drafting)
4. **Commit**: 노션 API를 통해 최종 저장

---

## 2. 상세 기능 명세 (Detailed Requirements)

### F-01. 영상 데이터 수집 및 전처리 (Video Ingestion)

사용자가 입력한 링크를 통해 영상 정보를 추출하고 텍스트화하는 기능입니다.

| **항목** | **상세 로직** |
| --- | --- |
| **Input** | `YouTube URL` (String) |
| **Validation** | 1. 정규식 검증: `youtube.com` 또는 `youtu.be` 도메인 확인
2. 영상 길이 제한: 2시간 이내 (비용 최적화) |
| **Process** | 1. **메타데이터 추출**: 제목, 채널명, 게시일, 썸네일 URL
2. **자막 추출(Transcript)**:
 - Case A: 공식 자막(Manual/Auto) 존재 시 우선 사용
 - Case B: 자막 부재 시 `yt-dlp`로 오디오 다운로드 → Whisper API로 STT 변환
3. **청킹(Chunking)**: 타임스탬프 기준 5분 단위 또는 논리적 문단 단위 분할 |
| **Output** | `Video Metadata` (Object), `Transcript List` (Array of Objects) |

### F-02. 지능형 요약 및 분석 (Analysis Agent)

단순 요약이 아닌, Notion의 블록 구조(Toggle, Heading)에 적합한 형태로 변환합니다.

| **항목** | **상세 로직** |
| --- | --- |
| **Input** | `Transcript List` |
| **Process** | 1. **챕터 요약**: 전체 내용을 서론/본론/결론이 아닌, **타임스탬프 기반 섹션**으로 구분
2. **키워드 추출**: 본문 내 빈출 단어 + 문맥상 중요 단어 Top 3 추출
3. **한 줄 요약**: 영상의 핵심 주제를 1문장으로 압축 |
| **Output** | `Summary` (Markdown String - Toggle 구조 포함), `Keywords` (List[String]) |

### F-03. 개인 지식 검색 및 연관 추천 (RAG & Librarian Agent)

영상의 키워드를 바탕으로 사용자의 Notion에서 관련 문서를 탐색합니다. 

| **항목** | **상세 로직** |
| --- | --- |
| **Input** | `Keywords` (from F-02) |
| **Process** | 1. **Notion API 검색**: 키워드에 매칭되는 문서 검색
2. **Re-ranking (LLM)**: 검색된 상위 10개 문서 중, 현재 영상 내용과 '논리적 연관성'이 높은 상위 3개 필터링
3. **이유 생성**: 왜 이 문서가 추천되었는지 1문장 코멘트 생성 (예: "이 영상의 트랜스포머 설명은 3달 전 정리한 논문 리뷰와 유사합니다.") |
| **Output** | `Related Documents` (List: Title, URL, Similarity Score, Reason) |

### F-04. 스키마 매핑 및 프리뷰 (Schema Mapper Agent) → 개발하면서 결정하기

**[핵심 기능]** 영상 정보를 사용자의 노션 DB 규칙에 맞춰 변환합니다.

| **항목** | **상세 로직** |
| --- | --- |
| **Input** | `Video Metadata`, `Summary`, `Keywords`, `Notion DB Schema`(API로 미리 조회됨) |
| **Process** | 1. **속성 매칭 (Mapping Logic)**:
 - `Title` → DB 'Name' 속성
 - `URL` → DB 'URL' 속성
 - `Keywords` → DB 'Multi-select' 속성 (기존 옵션값 우선 매칭, 없으면 신규 생성)
 - `Date` → DB 'Date' 속성 (영상 게시일 or 현재 날짜)
 - `Status` → 사용자 설정 Default값 (예: 'To Review')
2. **본문 구성**: 요약문(Toggle) + 원본 영상 링크 + 추천된 연관 문서 링크(Relation or Mention) |
| **Output** | `Draft Data` (JSON Object) - 프론트엔드 프리뷰용 |

### F-05. 최종 저장 및 동기화 (Notion Sync) → 그냥 노션 한 페이지에 md 형식으로 저장하기

사용자가 프리뷰 확인 후 '저장' 버튼 클릭 시 수행됩니다.

| **항목** | **상세 로직** |
| --- | --- |
| **Input** | `Draft Data` (사용자가 수정한 최종본) |
| **Process** | 1. **Page Create**: 노션 API `pages.create` 호출
2. **Block Append**: 생성된 페이지 내부에 요약 내용(Block) 추가
3. Vector Update: 저장된 새로운 페이지를 즉시 Vector DB에 임베딩하여 추가 (실시간 지식 업데이트) |
| **Output** | `Success Message`, `New Page URL` |

---

## 3. 데이터 구조 명세 (Data Schema)

개발 시 프론트엔드-백엔드 간 주고받을 핵심 데이터 모델입니다. (TypeScript/Pydantic 기준)

### 3.1 Notion Schema (System이 인지하는 사용자의 DB 구조) → 추후 진행 필요

JSON

```json
{
  "database_id": "abcd-1234...",
  "properties": {
    "Status": { "type": "select", "options": ["To Do", "In Progress", "Done"] },
    "Category": { "type": "multi_select", "options": ["AI", "Dev", "Design"] },
    "Review Date": { "type": "date" },
    "Link": { "type": "url" }
  }
}
```

### 3.2 Draft Data (저장 전 프리뷰 데이터) → 추후 진행 필요

JSON

```json
{
  "target_database_id": "abcd-1234...",
  "properties_payload": {
    "Name": { "title": [{ "text": { "content": "[요약] 앤드류 응의 AI 강의" } }] },
    "Category": { "multi_select": [{ "name": "AI" }] }, // 매핑된 결과
    "Status": { "select": { "name": "To Do" } },
    "Link": { "url": "https://youtu.be/..." }
  },
  "content_blocks": [
    {
      "object": "block",
      "type": "heading_2",
      "heading_2": { "rich_text": [{ "text": { "content": "핵심 요약" } }] }
    },
    {
      "object": "block",
      "type": "toggle",
      "toggle": { "rich_text": [{ "text": { "content": "00:00 ~ 05:00: AI의 역사" } }] }
      // children blocks containing bullet points
    }
  ]
}
```

---

## 4. 예외 처리 (Exception Handling)

| **상황** | **에러 코드** | **처리 시나리오** |
| --- | --- | --- |
| **유효하지 않은 URL** | `ERR_INVALID_URL` | "유효한 유튜브 링크가 아닙니다." 토스트 메시지 출력 |
| **자막 생성 실패** | `ERR_STT_FAILED` | Whisper API 오류 시, "오디오 분석에 실패했습니다. 잠시 후 다시 시도해주세요." 출력 (재시도 로직 3회) |
| **노션 속성 불일치** | `WARN_SCHEMA_MISMATCH` | 사용자의 DB 속성(Option)에 없는 키워드가 생성될 경우, 프리뷰에서 'New' 배지로 표시하여 사용자 확인 유도 |
| **API Rate Limit** | `ERR_NOTION_RATE` | 노션 API 429 에러 발생 시, 백엔드 큐(Queue)에서 지수 백오프(Exponential Backoff)로 재요청 |

---

## 5. UI/UX 요구사항 (Non-Functional)

- **Streaming UI**: 분석 및 요약이 진행되는 동안, 완료된 텍스트부터 실시간으로 화면에 뿌려져야 함 (Loading Spinner만 돌면 이탈률 증가).
- **Editable Preview**: AI가 매핑한 태그나 요약 내용은 저장하기 전에 사용자가 직접 수정할 수 있어야 함.
- **One-Click Relation**: 추천된 과거 문서(RAG 결과)를 클릭 한 번으로 현재 페이지의 DB에 추가할 수 있어야 함.