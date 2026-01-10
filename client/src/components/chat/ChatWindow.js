"use client";

import { useRef, useEffect, useState } from "react";
import { useChatStore } from "@/stores/chatStore";
import { useAnalysisStore } from "@/stores/analysisStore";
import { summarizeDialogue } from "@/lib/api";
import ChatInput from "./ChatInput";
import MessageContent from "./MessageContent";

export default function ChatWindow() {
  const messages = useChatStore((state) => state.messages);
  const isStreaming = useChatStore((state) => state.isStreaming);
  const metadata = useAnalysisStore((state) => state.metadata);
  const messagesEndRef = useRef(null);

  const [isSummarizing, setIsSummarizing] = useState(false);
  const [summaryResult, setSummaryResult] = useState(null);

  // 새 메시지가 추가되면 스크롤
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // 노션에 저장 버튼 클릭 핸들러
  const handleSaveToNotion = async () => {
    if (messages.length === 0 || isSummarizing) return;

    setIsSummarizing(true);
    setSummaryResult(null);

    try {
      const result = await summarizeDialogue(messages);
      setSummaryResult(result);
      console.log("대화 요약 결과:", result);
      // TODO: 노션 저장 로직 추가
    } catch (error) {
      console.error("대화 요약 실패:", error);
      alert(`대화 요약에 실패했습니다: ${error.message}`);
    } finally {
      setIsSummarizing(false);
    }
  };

  return (
    <div className="flex h-full flex-col rounded-lg border border-slate-200 bg-white">
      {/* 헤더 */}
      <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
        <div>
          <h3 className="font-medium text-slate-900">AI 챗봇</h3>
          <p className="text-xs text-slate-500">
            {metadata
              ? `"${metadata.title}" 영상에 대해 질문하세요`
              : "영상을 분석하면 관련 질문을 할 수 있습니다"}
          </p>
        </div>
        {messages.length > 0 && (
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
                className={`flex ${
                  message.role === "user" ? "justify-end" : "justify-start"
                }`}
              >
                <div
                  className={`max-w-[80%] rounded-lg px-4 py-2 ${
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
        <ChatInput />
      </div>
    </div>
  );
}
