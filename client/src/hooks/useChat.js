"use client";

import { useCallback } from "react";
import { streamChatMessage } from "@/lib/api";
import { useChatStore } from "@/stores/chatStore";
import { useAnalysisStore } from "@/stores/analysisStore";

export function useChat() {
  const { addMessage, appendToLastMessage, setStreaming, getChatHistory } = useChatStore();
  const isStreaming = useChatStore((state) => state.isStreaming);

  const sendMessage = useCallback(
    async (message) => {
      if (!message.trim() || isStreaming) return;

      // 사용자 메시지 추가
      addMessage({ role: "user", content: message });

      // 빈 AI 응답 메시지 추가 (스트리밍용)
      addMessage({ role: "assistant", content: "" });

      setStreaming(true);

      try {
        // 영상 컨텍스트 가져오기
        const videoContext = useAnalysisStore.getState().getVideoContext();

        // 대화 기록 가져오기 (현재 메시지 제외)
        const history = getChatHistory().slice(0, -2); // 방금 추가한 user, assistant 제외

        // 스트리밍 요청
        await streamChatMessage(
          message,
          videoContext,
          history,
          (chunk) => {
            appendToLastMessage(chunk);
          }
        );
      } catch (error) {
        // 에러 발생 시 마지막 메시지 업데이트
        appendToLastMessage(`\n\n[오류: ${error.message}]`);
      } finally {
        setStreaming(false);
      }
    },
    [addMessage, appendToLastMessage, setStreaming, getChatHistory, isStreaming]
  );

  return {
    sendMessage,
    isStreaming,
  };
}
