"use client";

import { useRef, useEffect, useState, useCallback } from "react";
import { useChatStore } from "@/stores/chatStore";
import { useAnalysisStore } from "@/stores/analysisStore";
import { useNotionStore } from "@/stores/notionStore";
import { summarizeDialogue, getNotionAuthUrl } from "@/lib/api";
import ChatInput from "./ChatInput";
import DatabaseSelectModal from "../notion/DatabaseSelectModal";

// 테스트용 더미 데이터
const TEST_SUMMARY_RESULT = {
  markdown: `# 대화 요약 (테스트)\n\n## TL;DR\n이것은 노션 저장 기능을 테스트하기 위한 더미 데이터입니다.\n\n## 주요 키워드\n\	este\\\u005C', 노션\', 저장\'

---\n\n## 주요 주제\n\n### 1. 테스트 모드 설명\n- 테스트 모드를 활성화하면 영상 분석 없이 노션 저장 기능을 테스트할 수 있습니다\n- Ctrl+Shift+T 단축키로 토글할 수 있습니다\n\n### 2. 기능 확인 항목\n- [ ] OAuth 인증 플로우\n- [ ] 데이터베이스 선택\n- [ ] 페이지 생성\n\n---\n\n## 액션 아이템\n- 🔴 테스트 완료 후 테스트 모드 비활성화하기\n`,
  overall_summary: "노션 저장 기능 테스트",
  topics: ["테스트 모드", "노션 연동"],
};

export default function ChatWindow() {
  const messages = useChatStore((state) => state.messages);
  const isStreaming = useChatStore((state) => state.isStreaming);
  const metadata = useAnalysisStore((state) => state.metadata);
  const { isConnected, setToken } = useNotionStore();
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
        <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
          <div>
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
          {(messages.length > 0 || isTestMode) && (
            <button
              onClick={handleSaveToNotion}
              disabled={isSummarizing || isStreaming}
              className="rounded-lg bg-slate-900 px-3 py-1.5 text-sm font-medium text-white transition-colors hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {isSummarizing ? "요약 중..." : "노션에 저장"}
            </button>
          )}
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
                  className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[80%] rounded-lg px-4 py-2 ${message.role === "user"
                        ? "bg-blue-600 text-white"
                        : "bg-slate-100 text-slate-900"
                    }`}
                  >
                    <p className="whitespace-pre-wrap text-sm">{message.content}</p>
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
          <ChatInput />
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
