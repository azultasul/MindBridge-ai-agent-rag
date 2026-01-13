# Client 구현 가이드

## 개발 환경

- **프레임워크**: Next.js 16 (App Router)
- **UI 라이브러리**: React 19 + React Compiler
- **스타일링**: TailwindCSS 4
- **상태 관리**: TanStack Query 5 + Zustand
- **패키지 관리**: pnpm

### 실행 명령어

```bash
pnpm install          # 의존성 설치
pnpm run dev          # 개발 서버 실행 (http://localhost:3000)
pnpm run build        # 프로덕션 빌드
pnpm run lint         # ESLint 실행
```

---

## 현재 구현된 구조

```
src/
├── app/
│   ├── layout.js              # 루트 레이아웃 (QueryProvider 포함)
│   └── page.js                # 메인 페이지 (URL 입력 + 분석 결과 + 채팅)
├── components/
│   ├── video/
│   │   ├── UrlInput.js        # YouTube URL 입력 폼
│   │   └── VideoInfo.js       # 영상 메타데이터, 키워드, 요약 표시
│   ├── chat/
│   │   ├── ChatWindow.js      # 채팅 컨테이너
│   │   └── ChatInput.js       # 메시지 입력창
│   └── SampleQueryProvider.js # TanStack Query 설정
├── hooks/
│   ├── useVideoAnalysis.js    # 영상 분석 API 호출
│   ├── useChat.js             # 채팅 API 호출 (스트리밍)
│   └── useSampleQuery.js      # 샘플 훅
├── stores/
│   ├── analysisStore.js       # 분석 결과 상태 (Zustand)
│   └── chatStore.js           # 채팅 상태 (Zustand)
└── lib/
    └── api.js                 # API 클라이언트
```

---

## 환경 변수

```bash
# .env.local
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

---

## 기능 1: YouTube 영상 분석 - 구현 완료

### 역할

사용자가 YouTube URL을 입력하면 서버에 분석 요청을 보내고 결과를 표시한다.

### 파일 구조

```
components/video/UrlInput.js    # URL 입력 폼
components/video/VideoInfo.js   # 분석 결과 표시
hooks/useVideoAnalysis.js       # API 호출 훅
stores/analysisStore.js         # 상태 관리
```

### URL 입력 컴포넌트 (`UrlInput.js`)

```javascript
const YOUTUBE_REGEX =
  /^(https?:\/\/)?(www\.)?(youtube\.com\/watch\?v=|youtu\.be\/)[\w-]+/;

export default function UrlInput() {
  const [url, setUrl] = useState("");
  const { analyze, isLoading } = useVideoAnalysis();

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!YOUTUBE_REGEX.test(url)) {
      setValidationError("유효한 YouTube URL을 입력해주세요.");
      return;
    }
    analyze(url);
  };

  return (
    <form onSubmit={handleSubmit}>
      <input
        type="text"
        value={url}
        onChange={(e) => setUrl(e.target.value)}
        placeholder="YouTube URL을 입력하세요"
        className="... text-slate-900 bg-white placeholder:text-slate-400"
        disabled={isLoading}
      />
      <button type="submit" disabled={isLoading}>
        {isLoading ? "분석 중..." : "분석"}
      </button>
    </form>
  );
}
```

### 분석 결과 표시 (`VideoInfo.js`)

- 영상 메타데이터 (썸네일, 제목, 채널, 길이)
- 핵심 키워드 (태그 형태)
- 영상 요약 (섹션별 토글)

### 분석 상태 관리 (`analysisStore.js`)

```javascript
export const useAnalysisStore = create((set) => ({
  isAnalyzing: false,
  metadata: null,
  summary: null,
  keywords: [],
  transcriptChunks: [],
  error: null,

  startAnalysis: () => set({ isAnalyzing: true, error: null }),
  setAnalysisResult: (result) =>
    set({
      isAnalyzing: false,
      metadata: result.metadata,
      summary: result.summary,
      keywords: result.keywords,
      transcriptChunks: result.transcript_chunks,
    }),
  setError: (error) => set({ isAnalyzing: false, error }),

  // 챗봇용 컨텍스트 생성
  getVideoContext: () => {
    const state = useAnalysisStore.getState();
    if (!state.metadata) return null;

    const transcript =
      state.transcriptChunks
        ?.map((chunk) => `[${formatTimestamp(chunk.start)}] ${chunk.text}`)
        .join("\n") || "";

    return {
      video_title: state.metadata.title,
      video_channel: state.metadata.channel,
      video_summary: state.summary?.one_line_summary || "",
      transcript: transcript,
      related_docs: [],
    };
  },
}));
```

### API 호출 훅 (`useVideoAnalysis.js`)

```javascript
export function useVideoAnalysis() {
  const { startAnalysis, setAnalysisResult, setError } = useAnalysisStore();

  const mutation = useMutation({
    mutationFn: (videoUrl) => analyzeVideo(videoUrl),
    onMutate: () => startAnalysis(),
    onSuccess: (data) => setAnalysisResult(data),
    onError: (error) => setError(error.message),
  });

  return {
    analyze: mutation.mutate,
    isLoading: mutation.isPending,
  };
}
```

---

## 기능 2: AI 챗봇 - 구현 완료

### 역할

분석된 영상 내용을 기반으로 사용자 질문에 스트리밍 방식으로 답변한다.

### 파일 구조

```
components/chat/ChatWindow.js   # 채팅 컨테이너
components/chat/ChatInput.js    # 메시지 입력창
hooks/useChat.js                # API 호출 훅
stores/chatStore.js             # 상태 관리
```

### 채팅 윈도우 (`ChatWindow.js`)

```javascript
export default function ChatWindow() {
  const messages = useChatStore((state) => state.messages);
  const metadata = useAnalysisStore((state) => state.metadata);

  return (
    <div className="flex h-full flex-col">
      {/* 헤더 */}
      <div className="border-b px-4 py-3">
        <h3>AI 챗봇</h3>
        <p>
          {metadata
            ? `"${metadata.title}" 영상에 대해 질문하세요`
            : "영상을 분석하면 질문할 수 있습니다"}
        </p>
      </div>

      {/* 메시지 영역 */}
      <div className="flex-1 overflow-y-auto p-4">
        {messages.map((message, idx) => (
          <MessageBubble key={idx} message={message} />
        ))}
      </div>

      {/* 입력 영역 */}
      <ChatInput />
    </div>
  );
}
```

### 채팅 입력 (`ChatInput.js`)

```javascript
export default function ChatInput() {
  const [input, setInput] = useState("");
  const { sendMessage, isStreaming } = useChat();
  const metadata = useAnalysisStore((state) => state.metadata);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || isStreaming) return;
    sendMessage(input.trim());
    setInput("");
  };

  const disabled = isStreaming || !metadata;

  return (
    <form onSubmit={handleSubmit}>
      <input
        value={input}
        onChange={(e) => setInput(e.target.value)}
        placeholder={
          metadata ? "메시지를 입력하세요..." : "먼저 영상을 분석해주세요"
        }
        disabled={disabled}
      />
      <button type="submit" disabled={disabled || !input.trim()}>
        {isStreaming ? <Spinner /> : "전송"}
      </button>
    </form>
  );
}
```

### 채팅 상태 관리 (`chatStore.js`)

```javascript
export const useChatStore = create((set) => ({
  messages: [],
  isStreaming: false,

  addMessage: (message) =>
    set((state) => ({ messages: [...state.messages, message] })),

  appendToLastMessage: (content) =>
    set((state) => {
      const messages = [...state.messages];
      if (messages.length > 0) {
        messages[messages.length - 1].content += content;
      }
      return { messages };
    }),

  setStreaming: (isStreaming) => set({ isStreaming }),

  clearMessages: () => set({ messages: [] }),
}));
```

### 채팅 훅 (`useChat.js`)

```javascript
export function useChat() {
  const {
    messages,
    addMessage,
    appendToLastMessage,
    isStreaming,
    setStreaming,
  } = useChatStore();

  const sendMessage = useCallback(
    async (message) => {
      // 사용자 메시지 추가
      addMessage({ role: "user", content: message });

      // 빈 AI 응답 추가 (스트리밍용)
      addMessage({ role: "assistant", content: "" });

      setStreaming(true);

      try {
        const videoContext = useAnalysisStore.getState().getVideoContext();
        const history = messages.map((m) => ({
          role: m.role,
          content: m.content,
        }));

        // SSE 스트리밍 호출
        await streamChatMessage(message, videoContext, history, (chunk) => {
          appendToLastMessage(chunk);
        });
      } finally {
        setStreaming(false);
      }
    },
    [messages]
  );

  return { sendMessage, isStreaming };
}
```

### API 클라이언트 - 스트리밍 (`lib/api.js`)

```javascript
export async function streamChatMessage(
  message,
  videoContext,
  chatHistory,
  onChunk
) {
  const res = await fetch(`${API_BASE}/api/v1/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      video_context: videoContext,
      chat_history: chatHistory,
      stream: true,
    }),
  });

  const reader = res.body.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    const chunk = decoder.decode(value);
    const lines = chunk.split("\n");

    for (const line of lines) {
      if (line.startsWith("data: ")) {
        const data = line.slice(6);
        if (data === "[DONE]") return;

        const parsed = JSON.parse(data);
        if (parsed.content) {
          onChunk(parsed.content);
        }
      }
    }
  }
}
```

---

## 메인 페이지 레이아웃 (`app/page.js`)

```javascript
export default function Home() {
  return (
    <main className="min-h-screen bg-slate-50">
      {/* 헤더 */}
      <header className="border-b bg-white">
        <h1>MindBridge</h1>
      </header>

      {/* 메인 컨텐츠 */}
      <div className="mx-auto max-w-7xl px-4 py-6">
        {/* URL 입력 */}
        <UrlInput />

        {/* Split View */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {/* 좌측: 영상 정보 */}
          <VideoInfo />

          {/* 우측: 챗봇 */}
          <ChatWindow />
        </div>
      </div>
    </main>
  );
}
```

---

## 미구현 기능 (예정)

### Notion OAuth 연동

- 사용자 Notion 계정 연결
- DB 선택 기능

### 관련 문서 표시 (RAG)

- 벡터 DB 검색 결과 표시
- 유사도 바 + 추천 이유

### Notion 저장

- 메타 정보 편집 (제목, 태그, 상태)
- 저장 버튼

---

## 스타일링 주의사항

### 입력 필드 텍스트 색상

입력 필드는 명시적으로 텍스트 색상을 지정해야 합니다:

```javascript
className = "... text-slate-900 bg-white placeholder:text-slate-400";
```

- `text-slate-900`: 입력 텍스트 색상 (검정)
- `bg-white`: 배경색 (흰색)
- `placeholder:text-slate-400`: 플레이스홀더 색상 (회색)

---

## 테스트

```bash
# 개발 서버 실행
pnpm run dev

# 빌드 테스트
pnpm run build

# 린트 검사
pnpm run lint
```

### 기능별 테스트 체크리스트

- [x] YouTube URL 입력 및 검증
- [x] 분석 결과 표시 (로딩 → 결과)
- [x] 채팅 메시지 전송/수신
- [x] 스트리밍 응답 표시
- [ ] Notion OAuth 연결/해제
- [ ] RAG 추천 카드 표시
- [ ] Notion 저장
