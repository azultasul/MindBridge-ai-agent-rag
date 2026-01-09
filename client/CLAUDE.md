# Client 구현 가이드

## 개발 환경

- **프레임워크**: Next.js 16 (App Router)
- **UI 라이브러리**: React 19 + React Compiler
- **스타일링**: TailwindCSS 4
- **상태 관리**: TanStack Query 5 + Zustand
- **패키지 관리**: pnpm
- **실행 명령어**:
  ```bash
  pnpm install          # 의존성 설치
  pnpm run dev          # 개발 서버 실행 (http://localhost:3000)
  pnpm run build        # 프로덕션 빌드
  pnpm run lint         # ESLint 실행
  ```

---

## 현재 구조

```
src/
├── app/
│   ├── layout.js        # 루트 레이아웃 (QueryProvider 포함)
│   └── page.js          # 간단한 쿼리 폼
├── components/
│   └── SampleQueryProvider.js  # TanStack Query 설정
├── hooks/
│   └── useSampleQuery.js       # 샘플 쿼리 훅
└── lib/
    └── api.js           # API 클라이언트
```

---

## 목표 구조

```
src/
├── app/
│   ├── layout.js                # 루트 레이아웃
│   ├── page.js                  # 대시보드 (메인)
│   ├── analyze/
│   │   └── page.js              # 분석 화면 (Split View)
│   └── auth/
│       └── notion/
│           └── page.js          # OAuth 콜백
├── components/
│   ├── providers/
│   │   └── QueryProvider.js     # TanStack Query 설정
│   ├── layout/
│   │   ├── Header.js            # 헤더 (로고 + 유저 메뉴)
│   │   ├── SplitView.js         # 좌우 분할 레이아웃
│   │   └── RecentActivity.js    # 최근 활동 카드
│   ├── video/
│   │   ├── UrlInput.js          # URL 입력 폼
│   │   ├── Player.js            # YouTube 임베드
│   │   └── SummaryPreview.js    # 요약 Toggle 리스트
│   ├── chat/
│   │   ├── ChatWindow.js        # 채팅 컨테이너
│   │   ├── MessageList.js       # 메시지 리스트
│   │   └── MessageInput.js      # 입력창
│   ├── notion/
│   │   ├── ConnectButton.js     # OAuth 버튼
│   │   ├── DatabaseSelector.js  # DB 선택
│   │   ├── MetaEditor.js        # 메타 편집
│   │   ├── TagSelector.js       # 태그 선택
│   │   └── SaveButton.js        # 저장 버튼
│   ├── rag/
│   │   └── RecommendCard.js     # 추천 문서 카드
│   └── common/
│       ├── StreamingText.js     # 스트리밍 텍스트
│       ├── StepIndicator.js     # 단계 표시
│       └── Skeleton.js          # 스켈레톤 UI
├── hooks/
│   ├── useVideoAnalysis.js
│   ├── useNotionSchema.js
│   ├── useSaveToNotion.js
│   ├── useSearch.js
│   ├── useChat.js
│   └── useStreamingResponse.js
├── stores/
│   ├── userStore.js             # 인증 상태
│   ├── analysisStore.js         # 분석 결과
│   └── chatStore.js             # 대화 내역
└── lib/
    ├── api.js                   # API 클라이언트
    └── youtube.js               # URL 파싱 유틸
```

---

## 기능 1: Notion OAuth 연동

### 역할
사용자가 Notion 계정을 연결하고 저장할 DB를 선택한다.

### 파일 구조
```
app/auth/notion/page.js         # OAuth 콜백 처리
components/notion/
├── ConnectButton.js            # [Notion 연결하기] 버튼
└── DatabaseSelector.js         # DB 선택 Dropdown
stores/userStore.js             # 인증 상태 관리
```

### 구현 내용

#### 1. OAuth 버튼 (`components/notion/ConnectButton.js`)
```jsx
"use client";

const NOTION_AUTH_URL = `https://api.notion.com/v1/oauth/authorize?client_id=${process.env.NEXT_PUBLIC_NOTION_CLIENT_ID}&response_type=code&owner=user&redirect_uri=${encodeURIComponent(window.location.origin + '/auth/notion')}`;

export default function ConnectButton() {
  const handleConnect = () => {
    window.location.href = NOTION_AUTH_URL;
  };

  return (
    <button
      onClick={handleConnect}
      className="flex items-center gap-2 rounded-lg bg-black px-4 py-2 text-white"
    >
      <NotionIcon />
      Notion 연결하기
    </button>
  );
}
```

#### 2. OAuth 콜백 (`app/auth/notion/page.js`)
```jsx
"use client";

import { useEffect } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { useUserStore } from "@/stores/userStore";

export default function NotionCallback() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const setAuth = useUserStore((state) => state.setAuth);

  useEffect(() => {
    const code = searchParams.get("code");
    if (code) {
      // 서버로 code 전달하여 access_token 교환
      fetch(`${process.env.NEXT_PUBLIC_API_BASE_URL}/api/v1/auth/notion/callback`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code }),
      })
        .then((res) => res.json())
        .then((data) => {
          setAuth(data.access_token, data.workspace_name);
          router.push("/");
        });
    }
  }, [searchParams]);

  return <div>Notion 연결 중...</div>;
}
```

#### 3. Zustand 스토어 (`stores/userStore.js`)
```javascript
import { create } from "zustand";
import { persist } from "zustand/middleware";

export const useUserStore = create(
  persist(
    (set) => ({
      isAuthenticated: false,
      accessToken: null,
      workspaceName: null,
      selectedDatabaseId: null,

      setAuth: (accessToken, workspaceName) =>
        set({ isAuthenticated: true, accessToken, workspaceName }),

      setDatabase: (databaseId) =>
        set({ selectedDatabaseId: databaseId }),

      logout: () =>
        set({
          isAuthenticated: false,
          accessToken: null,
          workspaceName: null,
          selectedDatabaseId: null,
        }),
    }),
    { name: "user-storage" }
  )
);
```

#### 4. DB 선택 (`components/notion/DatabaseSelector.js`)
```jsx
"use client";

import { useQuery } from "@tanstack/react-query";
import { useUserStore } from "@/stores/userStore";

export default function DatabaseSelector() {
  const { accessToken, selectedDatabaseId, setDatabase } = useUserStore();

  const { data: databases } = useQuery({
    queryKey: ["databases"],
    queryFn: () => fetchDatabases(accessToken),
    enabled: !!accessToken,
  });

  return (
    <select
      value={selectedDatabaseId || ""}
      onChange={(e) => setDatabase(e.target.value)}
      className="rounded-md border px-3 py-2"
    >
      <option value="">저장할 DB 선택</option>
      {databases?.map((db) => (
        <option key={db.id} value={db.id}>
          {db.title}
        </option>
      ))}
    </select>
  );
}
```

---

## 기능 2: 대시보드 (메인 화면)

### 역할
YouTube URL을 입력받고, 최근 저장 활동을 표시한다.

### 파일 구조
```
app/page.js
components/video/UrlInput.js
components/layout/RecentActivity.js
```

### 구현 내용

#### 1. URL 입력 폼 (`components/video/UrlInput.js`)
```jsx
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

const YOUTUBE_REGEX = /^(https?:\/\/)?(www\.)?(youtube\.com\/watch\?v=|youtu\.be\/)[\w-]+/;

export default function UrlInput() {
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");
  const router = useRouter();

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!YOUTUBE_REGEX.test(url)) {
      setError("유효한 YouTube URL을 입력해주세요");
      return;
    }
    router.push(`/analyze?url=${encodeURIComponent(url)}`);
  };

  return (
    <form onSubmit={handleSubmit} className="w-full max-w-2xl">
      <div className="flex gap-2">
        <input
          type="text"
          value={url}
          onChange={(e) => {
            setUrl(e.target.value);
            setError("");
          }}
          placeholder="분석할 YouTube 링크를 입력하세요"
          className="flex-1 rounded-lg border px-4 py-3 text-lg outline-none focus:border-blue-500"
        />
        <button
          type="submit"
          className="rounded-lg bg-blue-600 px-6 py-3 font-medium text-white hover:bg-blue-700"
        >
          분석
        </button>
      </div>
      {error && <p className="mt-2 text-sm text-red-500">{error}</p>}
    </form>
  );
}
```

#### 2. 대시보드 페이지 (`app/page.js`)
```jsx
import UrlInput from "@/components/video/UrlInput";
import RecentActivity from "@/components/layout/RecentActivity";
import Header from "@/components/layout/Header";

export default function Dashboard() {
  return (
    <div className="min-h-screen bg-gray-50">
      <Header />
      <main className="flex flex-col items-center px-4 pt-20">
        <h1 className="mb-8 text-3xl font-bold text-gray-900">
          YouTube 영상을 Notion 지식으로
        </h1>
        <UrlInput />
        <RecentActivity className="mt-16" />
      </main>
    </div>
  );
}
```

#### 3. 최근 활동 (`components/layout/RecentActivity.js`)
```jsx
"use client";

import { useQuery } from "@tanstack/react-query";

export default function RecentActivity({ className }) {
  const { data: activities } = useQuery({
    queryKey: ["recent-activities"],
    queryFn: fetchRecentActivities,
  });

  return (
    <section className={className}>
      <h2 className="mb-4 text-xl font-semibold">최근 저장한 영상</h2>
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {activities?.map((activity) => (
          <div
            key={activity.id}
            className="overflow-hidden rounded-lg bg-white shadow"
          >
            <img
              src={activity.thumbnail}
              alt={activity.title}
              className="h-40 w-full object-cover"
            />
            <div className="p-4">
              <h3 className="font-medium">{activity.title}</h3>
              <p className="mt-1 text-sm text-gray-500">{activity.savedAt}</p>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
```

---

## 기능 3: 분석 화면 (Split View)

### 역할
영상 분석 결과를 보여주고, 채팅 및 편집 기능을 제공한다.

### 파일 구조
```
app/analyze/page.js
components/layout/SplitView.js

# 좌측 패널 (40%)
components/video/Player.js
components/chat/ChatWindow.js
components/chat/MessageList.js
components/chat/MessageInput.js

# 우측 패널 (60%)
components/video/SummaryPreview.js
components/notion/MetaEditor.js
components/notion/TagSelector.js
components/notion/SaveButton.js
components/rag/RecommendCard.js
```

### 구현 내용

#### 1. Split View 레이아웃 (`components/layout/SplitView.js`)
```jsx
export default function SplitView({ left, right }) {
  return (
    <div className="flex h-screen">
      <div className="w-2/5 overflow-y-auto border-r bg-white">
        {left}
      </div>
      <div className="w-3/5 overflow-y-auto bg-gray-50">
        {right}
      </div>
    </div>
  );
}
```

#### 2. 분석 페이지 (`app/analyze/page.js`)
```jsx
"use client";

import { useSearchParams } from "next/navigation";
import { useVideoAnalysis } from "@/hooks/useVideoAnalysis";
import SplitView from "@/components/layout/SplitView";
import Player from "@/components/video/Player";
import ChatWindow from "@/components/chat/ChatWindow";
import SummaryPreview from "@/components/video/SummaryPreview";
import MetaEditor from "@/components/notion/MetaEditor";
import RecommendCard from "@/components/rag/RecommendCard";
import SaveButton from "@/components/notion/SaveButton";
import StepIndicator from "@/components/common/StepIndicator";

export default function AnalyzePage() {
  const searchParams = useSearchParams();
  const url = searchParams.get("url");

  const { data, isLoading, steps } = useVideoAnalysis(url);

  if (isLoading) {
    return <StepIndicator steps={steps} />;
  }

  return (
    <>
      <SplitView
        left={
          <div className="flex flex-col">
            <Player videoId={data.metadata.videoId} />
            <ChatWindow />
          </div>
        }
        right={
          <div className="p-6">
            <MetaEditor metadata={data.metadata} />
            <SummaryPreview summary={data.summary} />
            <RecommendCard documents={data.relatedDocs} />
          </div>
        }
      />
      <SaveButton className="fixed bottom-6 right-6" />
    </>
  );
}
```

#### 3. YouTube 플레이어 (`components/video/Player.js`)
```jsx
export default function Player({ videoId }) {
  return (
    <div className="sticky top-0 aspect-video w-full bg-black">
      <iframe
        src={`https://www.youtube.com/embed/${videoId}`}
        className="h-full w-full"
        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
        allowFullScreen
      />
    </div>
  );
}
```

#### 4. 채팅 윈도우 (`components/chat/ChatWindow.js`)
```jsx
"use client";

import { useChatStore } from "@/stores/chatStore";
import MessageList from "./MessageList";
import MessageInput from "./MessageInput";

export default function ChatWindow() {
  const messages = useChatStore((state) => state.messages);

  return (
    <div className="flex flex-1 flex-col">
      <MessageList messages={messages} />
      <MessageInput />
    </div>
  );
}
```

#### 5. 메시지 입력 (`components/chat/MessageInput.js`)
```jsx
"use client";

import { useState } from "react";
import { useChatStore } from "@/stores/chatStore";
import { useChat } from "@/hooks/useChat";

export default function MessageInput() {
  const [input, setInput] = useState("");
  const addMessage = useChatStore((state) => state.addMessage);
  const { sendMessage, isStreaming } = useChat();

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!input.trim() || isStreaming) return;

    addMessage({ role: "user", content: input });
    setInput("");
    await sendMessage(input);
  };

  return (
    <form onSubmit={handleSubmit} className="border-t p-4">
      <div className="flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="질문을 입력하세요..."
          className="flex-1 rounded-lg border px-4 py-2 outline-none focus:border-blue-500"
          disabled={isStreaming}
        />
        <button
          type="submit"
          disabled={isStreaming}
          className="rounded-lg bg-blue-600 px-4 py-2 text-white disabled:opacity-50"
        >
          전송
        </button>
      </div>
    </form>
  );
}
```

#### 6. 요약 프리뷰 (`components/video/SummaryPreview.js`)
```jsx
"use client";

import { useState } from "react";

export default function SummaryPreview({ summary }) {
  // summary는 섹션별로 파싱된 배열
  // [{ timestamp: "00:00", title: "소제목", points: ["내용1", "내용2"] }]

  return (
    <section className="mt-6">
      <h2 className="mb-4 text-lg font-semibold">영상 요약</h2>
      <div className="space-y-2">
        {summary.sections?.map((section, idx) => (
          <ToggleSection key={idx} section={section} />
        ))}
      </div>
    </section>
  );
}

function ToggleSection({ section }) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <div className="rounded-lg border bg-white">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex w-full items-center justify-between p-4 text-left"
      >
        <span className="font-medium">
          {section.timestamp} {section.title}
        </span>
        <ChevronIcon className={isOpen ? "rotate-180" : ""} />
      </button>
      {isOpen && (
        <ul className="border-t px-4 py-3">
          {section.points.map((point, idx) => (
            <li key={idx} className="flex gap-2 py-1 text-gray-700">
              <span>•</span>
              <span>{point}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
```

#### 7. RAG 추천 카드 (`components/rag/RecommendCard.js`)
```jsx
"use client";

export default function RecommendCard({ documents }) {
  if (!documents?.length) return null;

  return (
    <section className="mt-6">
      <h2 className="mb-4 text-lg font-semibold">관련된 내 지식</h2>
      <div className="space-y-3">
        {documents.map((doc) => (
          <div
            key={doc.id}
            className="flex items-start justify-between rounded-lg border bg-white p-4"
          >
            <div>
              <a
                href={doc.url}
                target="_blank"
                rel="noopener noreferrer"
                className="font-medium text-blue-600 hover:underline"
              >
                {doc.title}
              </a>
              <p className="mt-1 text-sm text-gray-500">{doc.reason}</p>
              <div className="mt-2">
                <SimilarityBar score={doc.score} />
              </div>
            </div>
            <button className="text-gray-400 hover:text-red-500">
              <XIcon />
            </button>
          </div>
        ))}
      </div>
    </section>
  );
}

function SimilarityBar({ score }) {
  const percentage = Math.round(score * 100);
  return (
    <div className="flex items-center gap-2">
      <div className="h-2 w-20 rounded-full bg-gray-200">
        <div
          className="h-2 rounded-full bg-green-500"
          style={{ width: `${percentage}%` }}
        />
      </div>
      <span className="text-xs text-gray-500">{percentage}%</span>
    </div>
  );
}
```

#### 8. 저장 버튼 (`components/notion/SaveButton.js`)
```jsx
"use client";

import { useSaveToNotion } from "@/hooks/useSaveToNotion";
import { useAnalysisStore } from "@/stores/analysisStore";

export default function SaveButton({ className }) {
  const mappedData = useAnalysisStore((state) => state.mappedData);
  const { mutate: save, isPending, isSuccess } = useSaveToNotion();

  const handleSave = () => {
    save(mappedData);
  };

  return (
    <button
      onClick={handleSave}
      disabled={isPending}
      className={`rounded-lg bg-blue-600 px-6 py-3 font-medium text-white shadow-lg hover:bg-blue-700 disabled:opacity-50 ${className}`}
    >
      {isPending ? "저장 중..." : isSuccess ? "저장 완료!" : "Notion에 저장하기"}
    </button>
  );
}
```

---

## 기능 4: 스트리밍 UI

### 역할
분석 및 채팅 응답을 실시간으로 표시하여 체감 속도를 향상시킨다.

### 파일 구조
```
hooks/useStreamingResponse.js
components/common/StreamingText.js
components/common/StepIndicator.js
```

### 구현 내용

#### 1. Step Indicator (`components/common/StepIndicator.js`)
```jsx
export default function StepIndicator({ steps }) {
  // steps = [
  //   { label: "자막 추출", status: "completed" },
  //   { label: "요약 생성", status: "in_progress" },
  //   { label: "노션 검색", status: "pending" },
  // ]

  return (
    <div className="flex min-h-screen items-center justify-center">
      <div className="space-y-4">
        {steps.map((step, idx) => (
          <div key={idx} className="flex items-center gap-3">
            <StepIcon status={step.status} />
            <span
              className={
                step.status === "in_progress"
                  ? "animate-pulse font-medium"
                  : step.status === "completed"
                  ? "text-green-600"
                  : "text-gray-400"
              }
            >
              {step.label}
              {step.status === "in_progress" && "..."}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

function StepIcon({ status }) {
  if (status === "completed") return <CheckIcon className="text-green-600" />;
  if (status === "in_progress") return <Spinner />;
  return <CircleIcon className="text-gray-300" />;
}
```

#### 2. 스트리밍 텍스트 (`components/common/StreamingText.js`)
```jsx
"use client";

import { useEffect, useState } from "react";

export default function StreamingText({ text, speed = 20 }) {
  const [displayedText, setDisplayedText] = useState("");
  const [currentIndex, setCurrentIndex] = useState(0);

  useEffect(() => {
    if (currentIndex < text.length) {
      const timer = setTimeout(() => {
        setDisplayedText((prev) => prev + text[currentIndex]);
        setCurrentIndex((prev) => prev + 1);
      }, speed);
      return () => clearTimeout(timer);
    }
  }, [currentIndex, text, speed]);

  return (
    <span>
      {displayedText}
      {currentIndex < text.length && <span className="animate-pulse">▊</span>}
    </span>
  );
}
```

#### 3. SSE 훅 (`hooks/useStreamingResponse.js`)
```javascript
import { useState, useCallback } from "react";

export function useStreamingResponse() {
  const [content, setContent] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);

  const startStream = useCallback(async (url, body) => {
    setIsStreaming(true);
    setContent("");

    const response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value);
      const lines = chunk.split("\n");

      for (const line of lines) {
        if (line.startsWith("data: ")) {
          const data = JSON.parse(line.slice(6));
          setContent((prev) => prev + data.content);
        }
      }
    }

    setIsStreaming(false);
  }, []);

  return { content, isStreaming, startStream };
}
```

---

## 기능 5: 상태 관리

### Zustand 스토어

#### 1. 분석 스토어 (`stores/analysisStore.js`)
```javascript
import { create } from "zustand";

export const useAnalysisStore = create((set) => ({
  // 영상 메타데이터
  metadata: null,
  summary: null,
  keywords: [],
  transcriptChunks: [],

  // RAG 결과
  relatedDocs: [],

  // 매핑된 데이터 (편집 가능)
  mappedData: null,

  // Actions
  setAnalysisResult: (result) =>
    set({
      metadata: result.metadata,
      summary: result.summary,
      keywords: result.keywords,
      transcriptChunks: result.transcript_chunks,
    }),

  setRelatedDocs: (docs) => set({ relatedDocs: docs }),

  setMappedData: (data) => set({ mappedData: data }),

  updateMappedField: (field, value) =>
    set((state) => ({
      mappedData: { ...state.mappedData, [field]: value },
    })),

  reset: () =>
    set({
      metadata: null,
      summary: null,
      keywords: [],
      transcriptChunks: [],
      relatedDocs: [],
      mappedData: null,
    }),
}));
```

#### 2. 채팅 스토어 (`stores/chatStore.js`)
```javascript
import { create } from "zustand";

export const useChatStore = create((set) => ({
  messages: [],
  threadId: null,

  addMessage: (message) =>
    set((state) => ({
      messages: [...state.messages, message],
    })),

  updateLastMessage: (content) =>
    set((state) => {
      const messages = [...state.messages];
      if (messages.length > 0) {
        messages[messages.length - 1].content = content;
      }
      return { messages };
    }),

  setThreadId: (threadId) => set({ threadId }),

  clearMessages: () => set({ messages: [], threadId: null }),
}));
```

### TanStack Query 훅

#### 1. 영상 분석 훅 (`hooks/useVideoAnalysis.js`)
```javascript
import { useQuery } from "@tanstack/react-query";
import { useAnalysisStore } from "@/stores/analysisStore";

export function useVideoAnalysis(url) {
  const setAnalysisResult = useAnalysisStore((state) => state.setAnalysisResult);

  return useQuery({
    queryKey: ["video-analysis", url],
    queryFn: async () => {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_BASE_URL}/api/v1/video/analyze`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url }),
        }
      );
      const data = await response.json();
      setAnalysisResult(data);
      return data;
    },
    enabled: !!url,
  });
}
```

#### 2. 노션 저장 훅 (`hooks/useSaveToNotion.js`)
```javascript
import { useMutation } from "@tanstack/react-query";
import { useUserStore } from "@/stores/userStore";

export function useSaveToNotion() {
  const { accessToken, selectedDatabaseId } = useUserStore();

  return useMutation({
    mutationFn: async (mappedData) => {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_BASE_URL}/api/v1/notion/save`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${accessToken}`,
          },
          body: JSON.stringify({
            database_id: selectedDatabaseId,
            mapped_data: mappedData,
          }),
        }
      );
      return response.json();
    },
    onSuccess: (data) => {
      // 성공 토스트 표시
      // 노션 페이지 열기 옵션 제공
    },
  });
}
```

#### 3. 채팅 훅 (`hooks/useChat.js`)
```javascript
import { useCallback } from "react";
import { useChatStore } from "@/stores/chatStore";
import { useStreamingResponse } from "./useStreamingResponse";

export function useChat() {
  const { threadId, addMessage, updateLastMessage } = useChatStore();
  const { isStreaming, startStream } = useStreamingResponse();

  const sendMessage = useCallback(
    async (message) => {
      // 빈 응답 메시지 추가
      addMessage({ role: "assistant", content: "" });

      // 스트리밍 시작
      await startStream(
        `${process.env.NEXT_PUBLIC_API_BASE_URL}/api/v1/chat`,
        { message, thread_id: threadId }
      );
    },
    [threadId, addMessage, startStream]
  );

  return { sendMessage, isStreaming };
}
```

---

## 유틸리티

### YouTube URL 파싱 (`lib/youtube.js`)
```javascript
export function extractVideoId(url) {
  const patterns = [
    /(?:youtube\.com\/watch\?v=|youtu\.be\/)([^&\n?#]+)/,
    /youtube\.com\/embed\/([^&\n?#]+)/,
  ];

  for (const pattern of patterns) {
    const match = url.match(pattern);
    if (match) return match[1];
  }

  return null;
}

export function isValidYouTubeUrl(url) {
  return extractVideoId(url) !== null;
}

export function getThumbnailUrl(videoId) {
  return `https://img.youtube.com/vi/${videoId}/maxresdefault.jpg`;
}
```

### API 클라이언트 (`lib/api.js`)
```javascript
const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export async function fetchWithAuth(endpoint, options = {}) {
  const token = localStorage.getItem("notion-token");

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token && { Authorization: `Bearer ${token}` }),
      ...options.headers,
    },
  });

  if (!response.ok) {
    throw new Error(`API Error: ${response.status}`);
  }

  return response.json();
}
```

---

## 환경 변수

```bash
# .env.local
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_NOTION_CLIENT_ID=your_notion_client_id
```

---

## 의존성 추가

```bash
# Zustand (상태 관리)
pnpm add zustand

# 아이콘 (선택)
pnpm add lucide-react
```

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

- [ ] Notion OAuth 연결/해제
- [ ] DB 선택 및 저장
- [ ] YouTube URL 입력 및 검증
- [ ] 분석 결과 표시 (로딩 → 결과)
- [ ] 채팅 메시지 전송/수신
- [ ] 스트리밍 텍스트 표시
- [ ] 메타 정보 편집
- [ ] RAG 추천 카드 표시/삭제
- [ ] Notion 저장 성공/실패
