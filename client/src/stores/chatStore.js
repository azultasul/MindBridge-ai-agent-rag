import { create } from "zustand";

export const useChatStore = create((set, get) => ({
  // 메시지 목록
  messages: [],

  // 스트리밍 상태
  isStreaming: false,

  // 키워드 옵션 상태
  pendingKeyword: null, // 선택 대기 중인 키워드
  showKeywordOptions: false, // 옵션 버튼 표시 여부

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

  // 키워드 옵션 관련 액션
  setPendingKeyword: (keyword) =>
    set({ pendingKeyword: keyword, showKeywordOptions: true }),

  clearPendingKeyword: () =>
    set({ pendingKeyword: null, showKeywordOptions: false }),

  clearMessages: () =>
    set({ messages: [], pendingKeyword: null, showKeywordOptions: false }),

  // 대화 기록 가져오기 (API 요청용)
  getChatHistory: () => {
    const state = get();
    return state.messages.map((msg) => ({
      role: msg.role,
      content: msg.content,
    }));
  },
}));
