"use client";

import { useRef, useEffect, useState, useCallback } from "react";
import { useChatStore } from "@/stores/chatStore";
import { useAnalysisStore } from "@/stores/analysisStore";
import { useNotionStore } from "@/stores/notionStore";
import { summarizeDialogue, streamChatMessage } from "@/lib/api";
import { getNotionAuthUrl } from "@/lib/notionApi";
import ChatInput from "./ChatInput";
import KeywordOptions from "./KeywordOptions";
import DatabaseSelectModal from "../notion/DatabaseSelectModal";
import MessageContent from "./MessageContent";

export default function ChatWindow() {
  const messages = useChatStore((state) => state.messages);
  const isStreaming = useChatStore((state) => state.isStreaming);
  const pendingKeyword = useChatStore((state) => state.pendingKeyword);
  const showKeywordOptions = useChatStore((state) => state.showKeywordOptions);
  const clearPendingKeyword = useChatStore(
    (state) => state.clearPendingKeyword
  );
  const addMessage = useChatStore((state) => state.addMessage);
  const metadata = useAnalysisStore((state) => state.metadata);
  const isConnected = useNotionStore((state) => state.isConnected);
  const workspaceInfo = useNotionStore((state) => state.workspaceInfo);
  const setToken = useNotionStore((state) => state.setToken);

  const messagesEndRef = useRef(null);
  const [isSummarizing, setIsSummarizing] = useState(false);
  const [summaryResult, setSummaryResult] = useState(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const lastSummarizedCountRef = useRef(0);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  useEffect(() => {
    const handleMessage = (event) => {
      if (event.data?.type === "notion-auth-success") {
        setToken(event.data.tokenData);
        if (summaryResult) {
          setIsModalOpen(true);
        }
      }
    };
    window.addEventListener("message", handleMessage);
    return () => window.removeEventListener("message", handleMessage);
  }, [setToken, summaryResult]);

  const startNotionAuth = useCallback(async () => {
    try {
      const authUrl = await getNotionAuthUrl();
      window.open(authUrl, "_blank");
    } catch (error) {
      console.error("Notion 인증 URL 가져오기 실패:", error);
      alert("Notion 연결에 실패했습니다.");
    }
  }, []);

  const handleSaveToNotion = async () => {
    if (messages.length === 0 || isSummarizing) return;

    const currentCount = messages.length;
    const hasNewMessages = currentCount !== lastSummarizedCountRef.current;

    if (summaryResult && !hasNewMessages) {
      if (isConnected) {
        setIsModalOpen(true);
      } else {
        startNotionAuth();
      }
      return;
    }

    setIsSummarizing(true);
    try {
      const result = await summarizeDialogue(messages);
      setSummaryResult(result);
      lastSummarizedCountRef.current = currentCount;

      if (isConnected) {
        setIsModalOpen(true);
      } else {
        startNotionAuth();
      }
    } catch (error) {
      console.error("대화 요약 실패:", error);
      alert(`대화 요약에 실패했습니다: ${error.message}`);
    } finally {
      setIsSummarizing(false);
    }
  };

  const handleSaveSuccess = (result) => {
    alert(`Notion에 저장되었습니다!`);
    if (result.pageUrl) {
      window.open(result.pageUrl, "_blank");
    }
    setSummaryResult(null);
  };

  // 키워드 옵션 선택 핸들러
  const handleKeywordOptionSelect = useCallback(
    async (source) => {
      if (!pendingKeyword || isStreaming) return;

      const keyword = pendingKeyword;
      clearPendingKeyword();

      // 사용자 선택 메시지 추가
      const userChoice =
        source === "video" ? "영상에서 설명해줘" : "Notion에서 찾아줘";
      addMessage({ role: "user", content: userChoice });

      // AI 응답 메시지 추가 (스트리밍용)
      addMessage({ role: "assistant", content: "" });

      const { setStreaming, appendToLastMessage, getChatHistory } =
        useChatStore.getState();
      setStreaming(true);

      try {
        const videoContext = useAnalysisStore.getState().getVideoContext();
        const history = getChatHistory().slice(0, -2);

        // 소스에 따라 다른 프롬프트 구성
        let prompt;
        if (source === "video") {
          prompt = `사용자가 '${keyword}'에 대해 질문했습니다. 영상 내용을 기반으로 '${keyword}'에 대해 자세히 설명해주세요. 영상에서 언급된 내용만 사용하고, 관련 타임스탬프가 있다면 포함해주세요.`;
        } else {
          prompt = `사용자가 '${keyword}'에 대해 질문했습니다. 사용자의 노션 문서에서 '${keyword}'와 관련된 내용을 찾아 설명해주세요. 노션 문서에 관련 내용이 없다면 그렇게 알려주세요.`;
        }

        await streamChatMessage(prompt, videoContext, history, (chunk) => {
          appendToLastMessage(chunk);
        });
      } catch (error) {
        appendToLastMessage(`\n\n[오류: ${error.message}]`);
      } finally {
        setStreaming(false);
      }
    },
    [pendingKeyword, isStreaming, clearPendingKeyword, addMessage]
  );

  return (
    <div className="flex h-full flex-col rounded-2xl border border-white/10 bg-white/5 shadow-2xl backdrop-blur-lg">
      {/* 헤더 */}
      <div className="border-b border-white/10 px-6 py-4">
        <h3 className="font-semibold text-white">AI 챗봇</h3>
        <p className="text-xs text-slate-400">
          {metadata
            ? `"${metadata.title}" 영상에 대해 질문하세요`
            : "영상을 분석하면 관련 질문을 할 수 있습니다"}
        </p>
      </div>

      {/* 메시지 영역 */}
      <div className="flex-1 overflow-y-auto p-6">
        {messages.length === 0 ? (
          <div className="flex h-full items-center justify-center text-center text-sm text-slate-400">
            <div className="space-y-2">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-gradient-to-br from-blue-500/20 to-violet-500/20">
                <svg
                  className="h-6 w-6 text-violet-400"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z"
                  />
                </svg>
              </div>
              <p>
                {metadata
                  ? "영상에 대해 궁금한 점을 질문해보세요!"
                  : "먼저 YouTube 영상을 분석해주세요."}
              </p>
            </div>
          </div>
        ) : (
          <div className="space-y-6">
            {messages.map((message, idx) => (
              <div
                key={idx}
                className={`flex items-start gap-3 ${
                  message.role === "user" ? "flex-row-reverse" : "flex-row"
                }`}
              >
                {/* 아이콘 */}
                <div
                  className={`flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full ${
                    message.role === "user"
                      ? "bg-gradient-to-br from-blue-500 to-violet-600"
                      : "bg-white/10"
                  }`}
                >
                  {message.role === "user" ? (
                    <svg
                      className="h-4 w-4 text-white"
                      fill="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" />
                    </svg>
                  ) : (
                    <svg
                      className="h-4 w-4 text-violet-400"
                      fill="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path d="M12 2a2 2 0 012 2c0 .74-.4 1.39-1 1.73V7h1a7 7 0 017 7h1a1 1 0 011 1v3a1 1 0 01-1 1h-1v1a2 2 0 01-2 2H6a2 2 0 01-2-2v-1H3a1 1 0 01-1-1v-3a1 1 0 011-1h1a7 7 0 017-7h1V5.73c-.6-.34-1-.99-1-1.73a2 2 0 012-2zM7.5 13a1.5 1.5 0 100 3 1.5 1.5 0 000-3zm9 0a1.5 1.5 0 100 3 1.5 1.5 0 000-3zM12 9a5 5 0 00-5 5v1h10v-1a5 5 0 00-5-5z" />
                    </svg>
                  )}
                </div>
                {/* 말풍선 */}
                <div
                  className={`relative max-w-[80%] rounded-2xl px-4 py-3 ${
                    message.role === "user"
                      ? "bg-gradient-to-r from-blue-500 to-violet-600 text-white"
                      : "border border-white/10 bg-white/5 text-slate-300"
                  }`}
                >
                  <MessageContent
                    content={message.content}
                    role={message.role}
                  />
                  {message.role === "assistant" &&
                    isStreaming &&
                    idx === messages.length - 1 && (
                      <span className="ml-1 inline-block h-4 w-1 animate-pulse bg-violet-400" />
                    )}
                </div>
              </div>
            ))}

            {/* 키워드 옵션 표시 */}
            {showKeywordOptions && pendingKeyword && (
              <div className="flex items-start gap-3">
                <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-white/10">
                  <svg
                    className="h-4 w-4 text-violet-400"
                    fill="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path d="M12 2a2 2 0 012 2c0 .74-.4 1.39-1 1.73V7h1a7 7 0 017 7h1a1 1 0 011 1v3a1 1 0 01-1 1h-1v1a2 2 0 01-2 2H6a2 2 0 01-2-2v-1H3a1 1 0 01-1-1v-3a1 1 0 011-1h1a7 7 0 017-7h1V5.73c-.6-.34-1-.99-1-1.73a2 2 0 012-2zM7.5 13a1.5 1.5 0 100 3 1.5 1.5 0 000-3zm9 0a1.5 1.5 0 100 3 1.5 1.5 0 000-3zM12 9a5 5 0 00-5 5v1h10v-1a5 5 0 00-5-5z" />
                  </svg>
                </div>
                <div className="max-w-[80%]">
                  <KeywordOptions
                    keyword={pendingKeyword}
                    workspaceName={workspaceInfo?.name}
                    onSelectVideo={() => handleKeywordOptionSelect("video")}
                    onSelectNotion={() => handleKeywordOptionSelect("notion")}
                    disabled={isStreaming}
                  />
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* 입력 영역 */}
      <div className="border-t border-white/10 p-4">
        <ChatInput
          onSaveToNotion={handleSaveToNotion}
          isSummarizing={isSummarizing}
          hasMessages={messages.length > 0}
        />
      </div>

      {/* 데이터베이스 선택 모달 */}
      <DatabaseSelectModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title={
          summaryResult?.page_title ||
          summaryResult?.overall_summary ||
          "대화 요약"
        }
        markdownContent={summaryResult?.markdown || ""}
        onSuccess={handleSaveSuccess}
      />
    </div>
  );
}
