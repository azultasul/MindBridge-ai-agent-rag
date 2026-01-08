## 1. UI/UX 흐름도 (Screen Flow)

사용자의 진입부터 최종 저장까지의 화면 이동 흐름입니다.

```mermaid
flowchart TD
    %% 노드 스타일 정의
    classDef page fill:#f9f9f9,stroke:#333,stroke-width:2px;
    classDef action fill:#e1f5fe,stroke:#0277bd,stroke-width:1px;
    classDef system fill:#fff3e0,stroke:#ef6c00,stroke-width:1px,stroke-dasharray: 5 5;

    Start((Start)) --> Landing["1. Landing Page"]:::page
    
    Landing -->|Login via Google| Auth{Notion 연동 여부}:::action
    Auth -- No --> Connect["2. Notion Auth Setup"]:::page
    Connect -->|Select Target DB| Dashboard
    Auth -- Yes --> Dashboard["3. Dashboard (Main)"]:::page

    Dashboard -->|Paste YouTube URL| Analyzing["4. Analyzing (Skeleton UI)"]:::system
    
    Analyzing -->|Stream Complete| SplitView["5. Review & keyword"]:::page
    
    subgraph "Main Workspace"
        SplitView -->|Chat Query| ChatBot[Q&A Interaction]:::action
        SplitView -->|Click 'KeyWord'| Searching[Searching to Notion...]:::system
        Searching --> ChatBot
        SplitView -->|Click 'Save'| Saving[Saving to Notion...]:::system
    end

    Saving --> Success["6. Success Toast / Modal"]:::page
    Success -->|View Page| OpenNotion[Open Notion App]:::action
    Success -->|New Video| Dashboard
```

---

## 2. 화면별 상세 와이어프레임 (Wireframe Description)

### #1. 온보딩 & 설정 (Setup)

최초 1회만 수행하는 과정입니다. 가장 중요한 것은 **"어떤 DB에 저장할 것인가"**를 선택하는 것입니다.

- **UI 요소**:
    - [Notion 연결하기] 버튼 (OAuth 2.0).
    - **DB Selector**: 사용자의 노션 내 데이터베이스 목록을 불러와 Dropdown으로 표시.
    - **Mapping Preview**: 선택한 DB의 속성(Properties)을 미리 보여줌 (예: "이 DB에는 Tag, Status, Date 속성이 있네요!").

### #2. 메인 대시보드 (Dashboard) - Empty State

사용자가 작업을 시작하는 화면입니다. 구글 검색창처럼 심플함이 생명입니다.

- **Center Layout**:
    - **Input Field**: "분석할 유튜브 링크를 입력하세요." (Large Size).
    - **Recent Activity**: 최근에 저장한 영상 리스트 (카드 형태).
- **Interaction**:
    - URL 붙여넣고 엔터 → 즉시 로딩 애니메이션 시작.

### #3. 분석 및 에디팅 (Review & Edit) - **[핵심 화면]**

화면이 좌우로 나뉘는 **Split View**입니다.

### A. 좌측 패널 (Source & Chat) - Width: 40%

사용자가 영상을 보며 궁금한 점을 묻거나 원본을 확인하는 공간입니다.

- **Video Player**: 상단에 유튜브 임베드 플레이어 (Sticky).
- **Chat Interface**:
    - 시스템 메시지: "영상 분석이 완료되었습니다. 3개의 핵심 키워드를 찾았습니다."
    - 사용자 입력창: "이 부분 좀 더 자세히 설명해줘", "이 내용은 빼줘".

### B. 우측 패널 (Knowledge Draft) - Width: 60%

- *"노션에 저장될 모습 미리보기"**입니다. 여기서 수정하면 실제 노션 데이터가 바뀝니다.
- **Header (Meta Info)**:
    - **Title**: 영상 제목 (수정 가능).
    - **Properties Form**:
        - `Status`: [To Do] (Select Box).
        - `Tags`: [AI, LLM] (Multi-select, X 버튼으로 삭제 가능).
        - `Date`: [Today] (Date Picker).
- **Body (Content)**:
    - **Summary Section**: 타임스탬프가 찍힌 토글(Toggle) 리스트.
        - `> 03:15 트랜스포머 구조의 핵심` (클릭 시 세부 내용 전개).
    - **RAG Recommendation (Card UI)**:
        - "📂 **관련된 내 지식**" 섹션.
        - [카드] **"딥러닝 기초 정리 (3달 전)"**
            - *Reason: "이 영상의 어텐션 메커니즘 설명과 유사합니다."*
            - Action: `[Link]` (연결 유지), `[Trash]` (연결 제외).
- **Footer (Floating Action)**:
    - `[Notion에 저장하기]` (Primary Button, Floating).

### #4. 저장 완료 (Success State)

사용자의 흐름을 끊지 않으면서 피드백을 줍니다.

- **Toast Message**: 우측 하단 팝업 "성공적으로 저장되었습니다!"
- **Action**: `[노션에서 보기]` 링크 제공.
- **Reset**: 입력창이 비워지고 다음 영상을 받을 준비 상태로 복귀.

---

## 3. 주요 UX 디테일 (Micro-Interactions)

### 3.1 Streaming Loading (체감 속도 향상)

- **상황**: 영상 분석이 오래 걸릴 수 있습니다 (특히 Whisper STT).
- **UX**:
    1. **Step Indicator**: "자막 다운로드 중..." -> "요약 생성 중..." -> "노션 검색 중..." 단계별 텍스트 표시.
    2. **Streaming Text**: 우측 패널의 요약문이 한 글자씩 타자 치듯 생성되는 효과 (ChatGPT 스타일)를 적용하여 멈춰있지 않다는 느낌을 줌.

### 3.2 Semantic Search Feedback (RAG 신뢰도)

- **상황**: 추천된 노션 문서가 엉뚱할 수 있음.
- **UX**:
    - 추천된 문서 카드 옆에 **유사도 점수(Similarity Score)**를 시각적(Bar or Color)으로 표시.
    - 사용자가 추천 카드를 삭제(X)하면, "다음부터는 이런 류의 문서는 추천하지 않음" 피드백으로 간주.

---