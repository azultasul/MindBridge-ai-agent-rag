"use client";

import { useCallback } from "react";
import { streamChatMessage } from "@/lib/api";
import { useChatStore } from "@/stores/chatStore";
import { useAnalysisStore } from "@/stores/analysisStore";

// 옵션 선택 패턴 감지
const VIDEO_OPTION_PATTERNS = [
  /^1(번)?$/,
  /^첫\s*번째$/,
  /^영상/,
  /^비디오/,
];

const NOTION_OPTION_PATTERNS = [
  /^2(번)?$/,
  /^두\s*번째$/,
  /^노션/,
  /^notion/i,
];

function detectOptionChoice(message) {
  const trimmed = message.trim();
  if (VIDEO_OPTION_PATTERNS.some((p) => p.test(trimmed))) return "video";
  if (NOTION_OPTION_PATTERNS.some((p) => p.test(trimmed))) return "notion";
  return null;
}

export function useChat() {
  const { addMessage, appendToLastMessage, setStreaming, getChatHistory } = useChatStore();
  const isStreaming = useChatStore((state) => state.isStreaming);
  const pendingKeyword = useChatStore((state) => state.pendingKeyword);
  const clearPendingKeyword = useChatStore((state) => state.clearPendingKeyword);

  const sendMessage = useCallback(
    async (message) => {
      if (!message.trim() || isStreaming) return;

      // 키워드 옵션 선택 감지
      if (pendingKeyword) {
        const choice = detectOptionChoice(message);
        if (choice) {
          const keyword = pendingKeyword;
          clearPendingKeyword();

          // 사용자 선택 메시지 추가 (버튼 클릭과 동일하게 통일)
          const userChoice =
            choice === "video" ? "영상에서 설명해줘" : "Notion에서 찾아줘";
          addMessage({ role: "user", content: userChoice });

          // AI 응답 메시지 추가 (스트리밍용)
          addMessage({ role: "assistant", content: "" });

          setStreaming(true);

          try {
            const videoContext = useAnalysisStore.getState().getVideoContext();
            const history = getChatHistory().slice(0, -2);

            let prompt;
            if (choice === "video") {
              prompt = `사용자가 '${keyword}'에 대해 질문했습니다. 영상 내용을 기반으로 '${keyword}'에 대해 자세히 설명해주세요. 영상에서 언급된 내용만 사용하고, 관련 타임스탬프가 있다면 포함해주세요.`;
            } else {
              prompt = `사용자가 '${keyword}'에 대해 질문했습니다. 사용자의 Notion 문서에서 '${keyword}'와 관련된 내용을 찾아 설명해주세요. Notion 문서에 관련 내용이 없다면 그렇게 알려주세요.`;
            }

            await streamChatMessage(prompt, videoContext, history, (chunk) => {
              appendToLastMessage(chunk);
            });
          } catch (error) {
            appendToLastMessage(`\n\n[오류: ${error.message}]`);
          } finally {
            setStreaming(false);
          }
          return;
        }
      }

      // 일반 메시지 처리
      // 키워드 옵션이 열려있지만 다른 메시지를 입력한 경우 옵션 닫기
      if (pendingKeyword) {
        clearPendingKeyword();
      }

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
    [addMessage, appendToLastMessage, setStreaming, getChatHistory, isStreaming, pendingKeyword, clearPendingKeyword]
  );

  return {
    sendMessage,
    isStreaming,
  };
}
