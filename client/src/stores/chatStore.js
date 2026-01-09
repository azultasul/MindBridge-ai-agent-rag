import { create } from "zustand";

export const useChatStore = create((set, get) => ({
  // 메시지 목록
  messages: [],

  // 스트리밍 상태
  isStreaming: false,

  // Actions
  addMessage: (message) =>
    set((state) => ({
      messages: [...state.messages, message],
    })),

  // 스트리밍 중 마지막 메시지 업데이트
  updateLastMessage: (content) =>
    set((state) => {
      const messages = [...state.messages];
      if (messages.length > 0) {
        messages[messages.length - 1] = {
          ...messages[messages.length - 1],
          content,
        };
      }
      return { messages };
    }),

  // 마지막 메시지에 텍스트 추가 (스트리밍용)
  appendToLastMessage: (chunk) =>
    set((state) => {
      const messages = [...state.messages];
      if (messages.length > 0) {
        messages[messages.length - 1] = {
          ...messages[messages.length - 1],
          content: messages[messages.length - 1].content + chunk,
        };
      }
      return { messages };
    }),

  setStreaming: (isStreaming) => set({ isStreaming }),

  clearMessages: () => set({ messages: [] }),

  // 대화 기록 가져오기 (API 요청용)
  getChatHistory: () => {
    const state = get();
    return state.messages.map((msg) => ({
      role: msg.role,
      content: msg.content,
    }));
  },
}));
