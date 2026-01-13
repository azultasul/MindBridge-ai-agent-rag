# MindBridge UI/UX 흐름도 (Updated)

문서 버전: v2.0 (구현 완료 기준)

## 1. 화면 흐름도 (Screen Flow)

사용자의 진입부터 최종 저장까지의 화면 이동 흐름입니다.

```mermaid
flowchart TD
    %% 노드 스타일 정의
    classDef page fill:#f9f9f9,stroke:#333,stroke-width:2px;
    classDef action fill:#e1f5fe,stroke:#0277bd,stroke-width:1px;
    classDef system fill:#fff3e0,stroke:#ef6c00,stroke-width:1px,stroke-dasharray: 5 5;

    Start((Start)) --> Landing["1. Landing Page (/)"]:::page

    Landing -->|Click '노션 연결하기'| Connect["2. Connect Page (/connect)"]:::page
    Connect -->|OAuth 인증| NotionAuth[Notion OAuth]:::system
    NotionAuth -->|인증 완료| Callback["3. Callback (/notion-callback)"]:::page
    Callback -->|자동 동기화 시작| SyncProgress[동기화 진행률 표시]:::system
    SyncProgress -->|완료| Landing

    Landing -->|YouTube URL 입력| Analyze["4. Analyze Page (/analyze)"]:::page

    subgraph "분석 페이지"
        Analyze -->|분석 진행| ProgressBar[AnalysisProgressBar]:::system
        ProgressBar -->|완료| SplitView["5. Split View"]:::page
        SplitView -->|채팅 질문| RAGSearch[RAG 검색]:::system
        RAGSearch -->|컨텍스트 검색| StreamResponse[스트리밍 응답]:::system
        SplitView -->|'요약 저장' 클릭| SaveModal[DB 선택 모달]:::action
        SplitView -->|'대화 저장' 클릭| SaveModal
    end

    SaveModal -->|저장 완료| Success["6. Success Toast"]:::page
    Success -->|노션에서 보기| OpenNotion[Notion 페이지 열기]:::action
```

---

## 2. 페이지별 상세 (구현 완료)

### 2.1 랜딩 페이지 (`/`) - page.js

메인 진입점입니다.

**UI 요소**:
- **Header**: 로고, 노션 연결 상태 표시
- **URL 입력창**: "YouTube 링크를 입력하세요" (UrlInput 컴포넌트)
- **기능 카드**: 서비스 소개 (FeatureCard 컴포넌트)
- **GlobalSyncIndicator**: 화면 상단 고정, 동기화 진행률 표시

**상태 관리**:
- `notionStore`: 노션 연결 상태 (Zustand)
- `analysisStore`: 영상 분석 상태

### 2.2 노션 연결 페이지 (`/connect`) - connect/page.js

Notion OAuth 인증을 시작하는 페이지입니다.

**UI 요소**:
- **NotionConnectButton**: OAuth 인증 시작 버튼
- 인증 완료 후 자동으로 `/notion-callback`으로 리다이렉트

**플로우**:
1. 버튼 클릭 → Notion OAuth 페이지 이동
2. 사용자 승인 → 콜백 URL로 리다이렉트
3. access_token 저장 → 자동 동기화 시작

### 2.3 노션 콜백 페이지 (`/notion-callback`) - notion-callback/page.js

OAuth 인증 완료 후 처리하는 페이지입니다.

**처리 로직**:
1. URL 파라미터에서 `access_token` 추출
2. `notionStore`에 토큰 저장
3. `syncAllNotionPages()` API 호출 → 백그라운드 동기화 시작
4. `startSync(taskId)` → 진행률 폴링 시작
5. 랜딩 페이지로 리다이렉트

### 2.4 분석 페이지 (`/analyze`) - analyze/page.js

**핵심 화면** - Split View 레이아웃

#### A. 좌측 패널 (영상 정보 + 요약) - Width: 50%

- **VideoInfo**: 영상 메타데이터 (제목, 채널, 썸네일)
- **YouTube Player**: 임베드 플레이어 (타임스탬프 클릭 시 이동)
- **Summary Section**:
  - 한 줄 요약
  - 섹션별 요약 (타임스탬프 + 소제목 + 핵심 포인트)
  - 키워드 태그
- **저장 버튼들**:
  - `[요약 저장]` → DatabaseSelectModal 열기
  - `[대화 저장]` → 대화 내용 저장

#### B. 우측 패널 (채팅) - Width: 50%

- **ChatWindow**: 대화 히스토리 표시
  - 시스템 메시지: "영상 분석이 완료되었습니다"
  - 사용자/AI 메시지 구분 표시
  - **타임스탬프 링크**: 클릭 시 영상 해당 시점으로 이동
  - **노션 출처**: RAG 검색 결과의 노션 문서 표시
- **ChatInput**: 질문 입력창
  - 엔터 또는 버튼으로 전송
  - 스트리밍 응답 중 입력 비활성화

### 2.5 진행률 표시 컴포넌트

#### AnalysisProgressBar
영상 분석 진행 상태를 단계별로 표시합니다.

**단계**:
1. "메타데이터 추출 중..."
2. "자막 추출 중..."
3. "요약 생성 중..."
4. "완료!"

#### GlobalSyncIndicator
노션 동기화 진행률을 화면 상단에 고정 표시합니다.

**UI**:
- 진행률 바 (0% ~ 100%)
- "동기화 중... (15/25)"
- 완료 시 자동 숨김 (3초 후)

---

## 3. 컴포넌트 구조

```
src/
├── app/
│   ├── layout.js              # 루트 레이아웃 + GlobalSyncIndicator
│   ├── page.js                # 랜딩 페이지
│   ├── connect/page.js        # 노션 연결
│   ├── notion-callback/page.js # OAuth 콜백
│   └── analyze/page.js        # 분석 + 채팅
├── components/
│   ├── layout/
│   │   └── Header.js          # 헤더 (로고, 노션 상태)
│   ├── video/
│   │   ├── UrlInput.js        # URL 입력창
│   │   └── VideoInfo.js       # 영상 정보 표시
│   ├── chat/
│   │   ├── ChatWindow.js      # 대화 히스토리
│   │   ├── ChatInput.js       # 메시지 입력
│   │   └── MessageContent.js  # 메시지 렌더링 (마크다운, 타임스탬프)
│   ├── notion/
│   │   ├── NotionConnectButton.js   # 연결 버튼
│   │   ├── DatabaseSelectModal.js   # DB 선택 모달
│   │   ├── SyncProgressIndicator.js # 동기화 진행률
│   │   └── GlobalSyncIndicator.js   # 상단 고정 진행률
│   ├── analyze/
│   │   └── AnalysisProgressBar.js   # 분석 진행률
│   └── ui/
│       └── FeatureCard.js     # 기능 소개 카드
├── stores/
│   ├── notionStore.js         # 노션 상태 (Zustand)
│   ├── chatStore.js           # 채팅 상태
│   └── analysisStore.js       # 분석 상태
└── hooks/
    ├── useVideoAnalysis.js    # 영상 분석 API
    ├── useChat.js             # 채팅 API (스트리밍)
    ├── useNotionSync.js       # 동기화 API + 폴링
    └── useNotionPages.js      # 노션 페이지 조회
```

---

## 4. 주요 UX 디테일 (구현 완료)

### 4.1 스트리밍 로딩

**영상 분석**:
- AnalysisProgressBar로 단계별 진행 상태 표시
- 각 단계 완료 시 다음 단계로 자동 전환

**채팅 응답**:
- SSE 스트리밍으로 실시간 텍스트 출력
- ChatGPT 스타일 타자 효과

### 4.2 동기화 진행률

**GlobalSyncIndicator**:
- 화면 상단 고정 (z-index: 50)
- 진행률 바 + 현재/전체 페이지 수
- 완료 시 성공 메시지 → 3초 후 자동 숨김
- 실패 시 에러 메시지 표시

### 4.3 타임스탬프 인터랙션

- 요약/채팅의 타임스탬프 클릭 → YouTube 플레이어 해당 시점 이동
- 형식: `[03:15]` 또는 `03:15`
- 링크: `https://youtu.be/{video_id}?t={seconds}`

### 4.4 RAG 검색 결과 표시

**채팅 응답에 포함**:
- 영상 관련: "[02:30] 해당 부분에서 설명하고 있습니다"
- 노션 관련: "노션 문서 '딥러닝 기초'에서 관련 내용을 찾았습니다"

---

## 5. 반응형 디자인

| 화면 크기 | 레이아웃 |
| --- | --- |
| Desktop (> 1024px) | Split View (50% / 50%) |
| Tablet (768px ~ 1024px) | Split View (탭 전환) |
| Mobile (< 768px) | 단일 컬럼 (스크롤) |

---

## 6. 상태 관리 (Zustand)

### notionStore
```javascript
{
  accessToken: string | null,
  workspaceName: string | null,
  isConnected: boolean,
  syncStatus: 'idle' | 'syncing' | 'completed' | 'failed',
  syncProgress: number,
  syncTotal: number,
  // actions
  setAccessToken, clearToken, startSync, updateSyncProgress, ...
}
```

### analysisStore
```javascript
{
  videoUrl: string,
  isAnalyzing: boolean,
  analysisResult: VideoAnalysisResult | null,
  error: string | null,
  // actions
  setVideoUrl, setAnalysisResult, reset, ...
}
```

### chatStore
```javascript
{
  messages: ChatMessage[],
  isLoading: boolean,
  // actions
  addMessage, setLoading, clearMessages, ...
}
```
