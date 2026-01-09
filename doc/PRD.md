# PRD: 영상 기반 지식 관리 및 노션(Notion) 연동 에이전트

## 1. 개요 (Overview)

- **프로젝트명:** MindBridge(영상 지식과 개인 노션을 잇는 다리)
- **한 줄 요약:** 유튜브 영상 내용을 자동으로 요약·키워드화하고, 해당 키워드와 연결된 사용자의 노션 문서를 불러와 LLM과 질의응답까지 가능한 지식 연동 서비스.
- **작성일 / 버전:** 2026.01.08 / **v2.0 (Revised based on AI Engineering Feasibility)**
- **담당자:** Insightube 모두
- **목적:** "저장"을 넘어선 "지식의 통합"을 통해, 노션을 죽은 창고가 아닌 **살아있는 지식 그래프**로 진화시킨다.

---

## 2. 문제 정의 (Problem Statement)

### 현재 문제

- **Context Switching:** 영상 학습 중 노션을 켜고, 페이지를 만들고, 속성을 설정하는 과정에서 학습 흐름이 끊김.
- **Low Recall (상기 부재):** 과거에 유사한 내용을 정리했음에도, 새 영상을 볼 때 떠오르지 않아 **중복 기록**하거나 **파편화**된 지식이 쌓임.
- **Schema Fatigue:** 매번 "제목, 태그, 요약, URL" 등을 DB 속성에 맞춰 수동 입력하는 것이 번거로움.

### 문제의 본질

- Notion은 저장소 기능은 훌륭하나, **능동적인 지식 추천(Active Recall)과 연결(Contextual Linking)** 기능이 부재함.
- 사용자는 단순 요약 툴이 아니라, **내 지식 체계(Schema)를 이해하는 비서**를 원함.

---

## 3. 목표 & 성공 지표 (Goals & Metrics)

### 3-1. 목표

- **Zero-friction:** 익스텐션이 아닌 웹 서비스로 개발할 것임
- **Personalized Schema:** LLM에게 스키마 정보를 주고, 이를 바탕으로 DB를 수정할 수 있게 하기
- **Knowledge Integration:** 단순 저장이 아닌, 기존 지식과의 **양방향 연결(Bidirectional Linking)** 달성.

### 3-2. KPI

- **키워드 검색 성공률:** 영상의 키워드에 적합한 노션 문서 검색한 비율
- **평균 저장 소요 시간(TTS):** 유튜브 링크 입력부터 노션 저장 완료까지 걸린 평균 시간
- **지식 재사용 질의 비율:** 챗봇 질의 중 기존 노션 문서를 참조해 답변한 비율

---

## 4. 타겟 사용자 (Target Users)

- **Primary:** 노션의 Relation, Rollup 기능을 적극 활용하며 지식을 체계적으로 관리하는 개발자, 연구자 (Power User).
- **Secondary:** 영상 학습 내용을 휘발시키지 않고 쉽고 빠르게 아카이빙하고 싶은 대학생, 취준생.

---

## 5. 유저 시나리오 (Revised)

### 핵심 시나리오 (Chrome Extension Flow)

1. **Trigger:** 사용자가 유튜브 영상 시청 중 브라우저 우측의 **[Second Brain] 사이드 패널** 실행. → 사용자가 유튜브 영상 링크를 챗봇에게 입력하면 대화 실행
2. **Analysis:** **`Video Analyst Agent`**가 실시간으로 스크립트를 분석 및 요약. → 입력 받은 유튜브 링크에서 자막을 가져와, 분석 및 요약 그리고 영상에서 키워드 3개를 추출
3. **Retrieval:** **`Librarian Agent`**가 사용자의 노션 DB를 탐색. → 사용자의 notion에서 키워드 3개와 유사한 문서 10개를 선정. 
영상에서 추출한 자막 텍스트 (요약한 데이터) / 키워드로 선정된 10개 문서 리스트 / 사용자가 10개 문서 중 선택한 문서(또는 10개 문서를 모두 벡터DB로)
    - *"이 영상은 3달 전 작성한 [LLM 구조론] 페이지와 연관성이 높습니다."* 라고 패널에 표시.
4. **Interaction:** 사용자가 최종적으로 요약된 데이터를 버튼을 통해 [AI 학습 DB]에 추가 그리고 사용자가 챗봇과 이야기 나눈 데이터를 버튼을 통해 [AI 학습 DB]에 추가.
5. **Schema Mapping:** **`Editor Agent`**가 [AI 학습 DB]의 속성(Tags, Status, Date)을 분석하여 데이터를 자동 매핑.
6. **Action:** 사용자가 매핑된 프리뷰(Preview) 확인 후 **[저장]** 클릭 → 노션에 자동 등록 및 기존 문서와 Relation 연결 완료.

---

## 6. 기능 요구사항 (Functional Requirements)

### 6-0. Logic 구현 단계

유튜브 자막 추출: 영상 자막(유튜브 api), 타임스탬프 기반 섹션 분리(유튜브 api에서 불러와지는지 확인 필요) → 자막 전체를 통으로 요약하기보다, 유튜브의 '챕터(타임스탬프)' 정보를 가져와서 챕터별로 요약을 생성하고 노션의 `Toggle`이나 `Heading`으로 정리

유튜브 자막이 없을 경우: whisper api로 오디오 추출 / whisper api에서 타임스탬프 제공

저장 기능 : 노션 api 사용하여 비디오 또는 대화 요약 문서를 저장

노션 검색 : 사용자 노션 데이터 키워드 검색 api 사용

### 6-1. AI Agent System (핵심 엔진)

| 에이전트 | 역할 및 기능 상세 | 우선순위 |
| --- | --- | --- |
| **Video Summarizing Agent** | 영상 내용 요약, 핵심 인사이트(키워드) 도출 | P0 |
| **Librarian Agent (RAG)** | (선택)검색 결과의 연관성을 검증(Re-ranking)하여 상위 3개 추천.
VectorDB-1. md 파일
VectorDB-2. txt 파일(타임스탬프있는 자막)
각 벡터DB를 RAG로 구현, 사용 | P0 |
| **Chating Agent** | 사용자 질의에 대한 답변 도출 | P0 |
| **Dialogue Summarization Agent** | 사용자와 챗봇이 나눈 대화를 주제별로 문서화하여 요약 | P0 |
| **Orchestrator Agent** | 전체 workflow를 담당하는 똑똑한 LLM | P0 |

추후 이야기 나누어야 하는 기능: 사용자의 노션 DB 메타데이터(속성명, 옵션 값)를 읽어옴.
영상 정보를 해당 스키마에 맞게 JSON 형태로 변환 (예: `Category: IT` → `Select Option: Tech`).

### 6-2. 고도화 기능

### [기능 A] 외부 관련 자료 제안

- 논문, 유튜브, 강의 등의 주제와 맞는 참고 자료를 같이 추천해준다.

### [기능 B] 유튜브 자막 성능 높이기

- whisper로 높은 품질의 자막을 추출한다.

### [기능 C] 노션 DB의 스키마를 커스텀

- 사용자마다 제각각 다른 노션 DB 스키마를 LLM에게 사용자 지정 노션 DB 스키마를 따로 주어서 커스텀할 수 있게 하는 기능

---

## 7. 비기능 요구사항 (Non-Functional Requirements)

### 성능 및 안정성

- **API Rate Limit 대응:** 노션 API 요청 큐(Queue) 관리 및 재시도(Retry) 로직 필수.
- **응답 속도:** 스트리밍(Streaming) UI를 적용하여 체감 대기 시간 최소화.

### 보안

- **OAuth 2.0:** 노션 공식 인증 방식 사용.
- **데이터 보관:** 사용자의 노션 원본 데이터는 벡터 인덱싱 용도로만 사용하며, 평문으로 서버에 영구 저장하지 않음.

---

## 8. 기술 스택 & 아키텍처 (Proposed Architecture)

### Client

- **Type:** 웹 서비스
- **Tech:** React, Next.js, JavaScript

### Server & AI

- **Framework:** Python FastAPI
- **Agent Orchestration:** **LangGraph** (에이전트 간의 순차적 작업 흐름 제어 용이)
- **LLM:** GPT-4o (Reasoning & Mapping 용), GPT-4o-mini (요약 및 단순 처리 용)
- **Vector DB:** Pinecone 또는 Weaviate (Hybrid Search 지원 여부 확인) → 추후 테스트하며 선택
- **Embedding:** OpenAI `text-embedding-3-small` 또는 로컬 경량 모델 → 언어/도메인에 맞게 선택

### Integration

- **Notion API:** Official SDK

---

## 9. 리스크 & 대응 전략

| 리스크 | 대응 전략 |
| --- | --- |
| **복잡한 DB 스키마** | 사용자가 처음 연동 시 '매핑 규칙'을 한 번 설정하게 하거나(Human-in-the-loop), 표준 템플릿 사용을 권장. |
| **RAG 정확도 저하** | 단순 의미 기반 검색 외에, 사용자가 설정한 '태그'나 '카테고리' 필터를 우선 적용하는 하이브리드 검색 구현. |
| **영상 처리 비용** | 긴 영상 전체를 처리하기보다, 자막(Transcript) 위주로 처리하고 필요한 경우에만 Vision API 사용 (비용 최적화). |

---

## 10. 핵심 차별점 (Revised)

> ❌ 기존: "영상을 요약해서 텍스트로 줍니다."
> 
> 
> ✅ **v1.2:** "당신의 **노션 DB 구조를 이해하는 AI 비서**가, 영상을 분석해 **가장 적절한 위치에 꽂아주고, 기존 지식과 연결**해 줍니다."
> (Key Enabler: Schema Mapping Agent + Personalized RAG)
>