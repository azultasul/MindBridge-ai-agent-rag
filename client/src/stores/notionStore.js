import { create } from "zustand";
import { persist } from "zustand/middleware";

export const useNotionStore = create(
  persist(
    (set, get) => ({
      // 연결 상태
      isConnected: false,
      accessToken: null,
      workspaceInfo: null, // { name, id, botId }

      // 페이지
      selectedPages: [], // 사용자가 선택한 페이지
      availablePages: [], // 검색으로 가져온 페이지 목록

      // UI 상태 (persist 되지 않음)
      isLoadingPages: false,
      error: null,

      // 온보딩 상태
      hasCompletedOnboarding: false,

      // Actions
      setConnection: (accessToken, workspaceInfo) =>
        set({
          isConnected: true,
          accessToken,
          workspaceInfo,
          error: null,
        }),

      disconnect: () =>
        set({
          isConnected: false,
          accessToken: null,
          workspaceInfo: null,
          selectedPages: [],
          availablePages: [],
          error: null,
        }),

      setAvailablePages: (pages) =>
        set({ availablePages: pages, isLoadingPages: false }),

      setSelectedPages: (pages) => set({ selectedPages: pages }),

      togglePageSelection: (page) => {
        const { selectedPages } = get();
        const exists = selectedPages.find((p) => p.id === page.id);
        if (exists) {
          set({
            selectedPages: selectedPages.filter((p) => p.id !== page.id),
          });
        } else {
          set({ selectedPages: [...selectedPages, page] });
        }
      },

      updatePagesContent: (pagesWithContent) => {
        const { selectedPages } = get();
        const updatedPages = selectedPages.map((selectedPage) => {
          const pageWithContent = pagesWithContent.find(
            (p) => p.id === selectedPage.id
          );
          return pageWithContent || selectedPage;
        });
        set({ selectedPages: updatedPages });
      },

      setLoadingPages: (isLoading) => set({ isLoadingPages: isLoading }),

      setError: (error) => set({ error }),

      completeOnboarding: () => set({ hasCompletedOnboarding: true }),

      // Helper: Notion 컨텍스트 생성 (챗봇 RAG용)
      getNotionContext: () => {
        const { selectedPages } = get();
        return selectedPages.map((page) => ({
          id: page.id,
          title: page.title,
          url: page.url,
          content: page.content,
          content_blocks: page.content_blocks || [],  // 블록 메타데이터 포함
        }));
      },
    }),
    {
      name: "notion-storage", // localStorage key
      partialize: (state) => ({
        // localStorage에 저장할 필드만 선택
        isConnected: state.isConnected,
        accessToken: state.accessToken,
        workspaceInfo: state.workspaceInfo,
        selectedPages: state.selectedPages,
        hasCompletedOnboarding: state.hasCompletedOnboarding,
      }),
    }
  )
);
