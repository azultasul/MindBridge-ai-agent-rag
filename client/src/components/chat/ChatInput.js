"use client";

import { useState } from "react";
import { useChat } from "@/hooks/useChat";
import { useAnalysisStore } from "@/stores/analysisStore";

export default function ChatInput({ onSaveToNotion, isSummarizing, hasMessages }) {
  const [input, setInput] = useState("");
  const { sendMessage, isStreaming } = useChat();
  const metadata = useAnalysisStore((state) => state.metadata);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || isStreaming) return;

    sendMessage(input.trim());
    setInput("");
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const disabled = isStreaming || !metadata;
  const saveDisabled = !hasMessages || isSummarizing || isStreaming;

  return (
    <form onSubmit={handleSubmit} className="flex gap-2">
      <input
        type="text"
        value={input}
        onChange={(e) => setInput(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder={
          metadata
            ? "메시지를 입력하세요..."
            : "먼저 영상을 분석해주세요"
        }
        className="flex-1 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm text-slate-900 outline-none placeholder:text-slate-400 focus:border-blue-500 focus:ring-1 focus:ring-blue-500 disabled:bg-slate-100"
        disabled={disabled}
      />
      <button
        type="submit"
        disabled={disabled || !input.trim()}
        className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
      >
        {isStreaming ? (
          <span className="flex items-center gap-2">
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
          </span>
        ) : (
          "전송"
        )}
      </button>
      <button
        type="button"
        onClick={onSaveToNotion}
        disabled={saveDisabled}
        className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {isSummarizing ? "요약 중..." : "노션에 저장"}
      </button>
    </form>
  );
}