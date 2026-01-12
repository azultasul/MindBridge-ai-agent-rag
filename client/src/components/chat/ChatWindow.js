"use client";

import { useRef, useEffect, useState, useCallback } from "react";
import { useChatStore } from "@/stores/chatStore";
import { useAnalysisStore } from "@/stores/analysisStore";
import { useNotionStore } from "@/stores/notionStore";
import { summarizeDialogue, getNotionAuthUrl } from "@/lib/api";
import ChatInput from "./ChatInput";
import DatabaseSelectModal from "../notion/DatabaseSelectModal";
import MessageContent from "./MessageContent";

// 테스트용 더미 데이터
const TEST_SUMMARY_RESULT = {
  markdown: `# 대화 요약 (테스트)\n\n## TL;DR\n이것은 노션 저장 기능을 테스트하기 위한 더미 데이터입니다.\n\n## 주요 키워드\n\'테스트\', \'노션\', \'저장\'

---\n\n## 주요 주제\n\n### 1. 테스트 모드 설명\n- 테스트 모드를 활성화하면 영상 분석 없이 노션 저장 기능을 테스트할 수 있습니다\n- Ctrl+Shift+T 단축키로 토글할 수 있습니다\n\n### 2. 기능 확인 항목\n- [ ] OAuth 인증 플로우\n- [ ] 데이터베이스 선택\n- [ ] 페이지 생성\n\n---\n\n## 액션 아이템\n- 🔴 테스트 완료 후 테스트 모드 비활성화하기\n`,
  overall_summary: "노션 저장 기능 테스트",
  topics: ["테스트 모드", "노션 연동"],
};

export default function ChatWindow() {
  const messages = useChatStore((state) => state.messages);
  const isStreaming = useChatStore((state) => state.isStreaming);
  const metadata = useAnalysisStore((state) => state.metadata);

  // 개별 selector 사용 (객체 반환 대신)
  const isConnected = useNotionStore((state) => state.isConnected);
  const setToken = useNotionStore((state) => state.setToken);

  const messagesEndRef = useRef(null);

  const [isTestMode, setIsTestMode] = useState(false);
  const [isSummarizing, setIsSummarizing] = useState(false);
  const [summaryResult, setSummaryResult] = useState(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const lastSummarizedCountRef = useRef(0); // 마지막으로 요약한 메시지 수


  // 새 메시지가 추가되면 스크롤
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // OAuth 콜백 메시지 수신
  useEffect(() => {
    const handleMessage = (event) => {
      if (event.data?.type === "notion-auth-success") {
        setToken(event.data.tokenData);
        // 인증 성공 후 모달 열기
        if (summaryResult) {
          setIsModalOpen(true);
        }
      }
    };

    window.addEventListener("message", handleMessage);
    return () => window.removeEventListener("message", handleMessage);
  }, [setToken, summaryResult]);

  // Notion OAuth 인증 시작
  const startNotionAuth = useCallback(async () => {
    try {
      const authUrl = await getNotionAuthUrl();
      // 새 탭으로 인증 페이지 열기
      window.open(authUrl, "_blank");
    } catch (error) {
      console.error("Notion 인증 URL 가져오기 실패:", error);
      alert("Notion 연결에 실패했습니다.");
    }
  }, []);

  // 노션에 저장 버튼 클릭 핸들러
  const handleSaveToNotion = async () => {
    // 테스트 모드가 아닐 때는 메시지가 있어야 함
    if (!isTestMode && messages.length === 0) return;
    if (isSummarizing) return;

    const currentCount = messages.length;
    const hasNewMessages = currentCount !== lastSummarizedCountRef.current;

    // 이미 요약이 있고 메시지가 변경되지 않았으면 요약 스킵
    if (summaryResult && !hasNewMessages && !isTestMode) {
      if (isConnected) {
        setIsModalOpen(true);
      } else {
        startNotionAuth();
      }
      return;
    }

    setIsSummarizing(true);

    try {
      // 테스트 모드일 때는 더미 데이터 사용
      const result = isTestMode
        ? TEST_SUMMARY_RESULT
        : await summarizeDialogue(messages);

      setSummaryResult(result);
      lastSummarizedCountRef.current = currentCount;
      console.log("대화 요약 결과:", result);

      // Notion 연결 여부 확인
      if (isConnected) {
        setIsModalOpen(true);
      } else {
        // 미연결 시 OAuth 시작
        startNotionAuth();
      }
    } catch (error) {
      console.error("대화 요약 실패:", error);
      alert(`대화 요약에 실패했습니다: ${error.message}`);
    } finally {
      setIsSummarizing(false);
    }
  };

  // 저장 성공 핸들러
  const handleSaveSuccess = (result) => {
    alert(`Notion에 저장되었습니다!`);
    if (result.pageUrl) {
      window.open(result.pageUrl, "_blank");
    }
    setSummaryResult(null);
  };

  return (
    <>
      {/* 테스트 모드 토글 버튼 */}
      <button
        onClick={() => setIsTestMode((prev) => !prev)}
        className={`fixed right-4 top-4 z-50 rounded-full px-3 py-1.5 text-xs font-medium shadow-lg transition-colors ${isTestMode
            ? "bg-amber-500 text-white hover:bg-amber-600"
            : "bg-slate-200 text-slate-600 hover:bg-slate-300"
        }`}
      >
        {isTestMode ? "TEST ON" : "TEST OFF"}
      </button>

      <div className="flex h-full flex-col rounded-lg border border-slate-200 bg-white">
        {/* 헤더 */}
        <div className="border-b border-slate-200 px-4 py-3">
          <h3 className="font-medium text-slate-900">
            AI 챗봇
            {isTestMode && (
              <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 text-xs font-normal text-amber-700">
                TEST
              </span>
            )}
          </h3>
          <p className="text-xs text-slate-500">
            {isTestMode
              ? "테스트 모드"
              : metadata
                ? `"${metadata.title}" 영상에 대해 질문하세요`
                : "영상을 분석하면 관련 질문을 할 수 있습니다"}
          </p>
        </div>

        {/* 메시지 영역 */}
        <div className="flex-1 overflow-y-auto p-4">
          {messages.length === 0 ? (
            <div className="flex h-full items-center justify-center text-center text-sm text-slate-400">
              {metadata ? (
                <p>영상에 대해 궁금한 점을 질문해보세요!</p>
              ) : (
                <p>먼저 YouTube 영상을 분석해주세요.</p>
              )}
            </div>
          ) : (
            <div className="space-y-4">
              {messages.map((message, idx) => (
                <div
                  key={idx}
                  className={`flex items-start gap-3 ${message.role === "user" ? "flex-row-reverse" : "flex-row"}`}
                >
                  {/* 아이콘 */}
                  <div
                    className={`flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full ${
                      message.role === "user"
                        ? "bg-blue-600 text-white"
                        : "bg-slate-200 text-slate-600"
                    }`}
                  >
                    {message.role === "user" ? (
                      <svg className="h-4 w-4" fill="currentColor" viewBox="0 0 24 24">
                        <path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" />
                      </svg>
                    ) : (
                      <svg className="h-4 w-4" fill="currentColor" viewBox="0 0 24 24">
                        <path d="M12 2a2 2 0 012 2c0 .74-.4 1.39-1 1.73V7h1a7 7 0 017 7h1a1 1 0 011 1v3a1 1 0 01-1 1h-1v1a2 2 0 01-2 2H6a2 2 0 01-2-2v-1H3a1 1 0 01-1-1v-3a1 1 0 011-1h1a7 7 0 017-7h1V5.73c-.6-.34-1-.99-1-1.73a2 2 0 012-2zM7.5 13a1.5 1.5 0 100 3 1.5 1.5 0 000-3zm9 0a1.5 1.5 0 100 3 1.5 1.5 0 000-3zM12 9a5 5 0 00-5 5v1h10v-1a5 5 0 00-5-5z" />
                      </svg>
                    )}
                  </div>
                  {/* 말풍선 */}
                  <div
                    className={`relative max-w-[80%] rounded-2xl px-4 py-3 ${
                      message.role === "user"
                        ? "bg-blue-600 text-white"
                        : "bg-slate-100 text-slate-900"
                    }`}
                  >
                    <MessageContent content={message.content} role={message.role} />
                    {message.role === "assistant" &&
                      isStreaming &&
                      idx === messages.length - 1 && (
                        <span className="ml-1 inline-block h-4 w-1 animate-pulse bg-slate-400" />
                      )}
                  </div>
                </div>
              ))}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* 입력 영역 */}
        <div className="border-t border-slate-200 p-4">
          <ChatInput
            onSaveToNotion={handleSaveToNotion}
            isSummarizing={isSummarizing}
            hasMessages={messages.length > 0 || isTestMode}
          />
        </div>

        {/* 데이터베이스 선택 모달 */}
        <DatabaseSelectModal
          isOpen={isModalOpen}
          onClose={() => setIsModalOpen(false)}
          title={summaryResult?.overall_summary || "대화 요약"}
          markdownContent={summaryResult?.markdown || ""}
          onSuccess={handleSaveSuccess}
        />
      </div>
    </>
  );
}
