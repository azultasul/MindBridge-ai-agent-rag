"use client";

import { useState, useRef, useEffect } from "react";
import { useChat } from "@/hooks/useChat";
import { useAnalysisStore } from "@/stores/analysisStore";

export default function ChatInput({
  onSaveToNotion,
  isSummarizing,
  hasMessages,
}) {
  const [input, setInput] = useState("");
  const { sendMessage, isStreaming } = useChat();
  const metadata = useAnalysisStore((state) => state.metadata);
  const textareaRef = useRef(null);

  // 텍스트 입력에 따라 높이 자동 조절
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`;
    }
  }, [input]);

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
    <form onSubmit={handleSubmit} className="flex items-end gap-3">
      <textarea
        ref={textareaRef}
        value={input}
        onChange={(e) => setInput(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder={
          metadata ? "메시지를 입력하세요..." : "먼저 영상을 분석해주세요"
        }
        rows={1}
        className="flex-1 resize-none rounded-xl border border-white/20 bg-white/10 px-4 py-2 text-sm text-white outline-none placeholder:text-slate-500 focus:border-violet-500 focus:ring-2 focus:ring-violet-500/50 disabled:opacity-50"
        disabled={disabled}
      />
      <button
        type="submit"
        disabled={disabled || !input.trim()}
        className="w-16 rounded-xl bg-gradient-to-r from-blue-500 to-violet-600 py-2 text-sm font-semibold text-white shadow-lg shadow-violet-500/20 transition-all hover:shadow-xl hover:shadow-violet-500/30 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {isStreaming ? (
          <span className="mx-auto flex h-5 w-5 animate-spin rounded-full border-2 border-white/50 border-t-white" />
        ) : (
          "전송"
        )}
      </button>
      <button
        type="button"
        onClick={onSaveToNotion}
        disabled={saveDisabled}
        className="w-16 rounded-xl border border-white/20 bg-white/5 py-2 text-sm text-slate-300 transition-colors hover:bg-white/10 hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
      >
        {isSummarizing ? (
          <span className="flex items-center justify-center gap-1">
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/50 border-t-white" />
          </span>
        ) : (
          "저장"
        )}
      </button>
    </form>
  );
}
