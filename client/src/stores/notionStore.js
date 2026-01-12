import { create } from "zustand";
import { persist } from "zustand/middleware";

export const useNotionStore = create(
  persist(
    (set, get) => ({
      // 연결 상태 (feature 기반)
      isConnected: false,
      accessToken: null,
      workspaceInfo: null, // { name, id, botId }

      // 페이지 (feature 기반 - RAG용)
      selectedPages: [], // 사용자가 선택한 페이지
      availablePages: [], // 검색으로 가져온 페이지 목록

      // 데이터베이스 (dev 기반 - 저장용)
      databases: [],
      selectedDatabaseId: null,

      // UI 상태 (persist 되지 않음)
      isLoadingPages: false,
      error: null,

      // 동기화 상태 (ephemeral, persist 되지 않음)
      syncStatus: null, // "pending" | "processing" | "completed" | "failed"
      syncTaskId: null,
      syncProgress: 0,
      syncTotal: 0,
      syncError: null,

      // 온보딩 상태
      hasCompletedOnboarding: false,

      // Actions - 연결 관리 (feature 우선)
      setConnection: (accessToken, workspaceInfo) =>
        set({
          isConnected: true,
          accessToken,
          workspaceInfo,
          error: null,
        }),

      // Deprecated: 하위 호환성을 위해 유지
      setToken: (tokenData) =>
        set({
          isConnected: true,
          accessToken: tokenData.access_token,
          workspaceInfo: {
            name: tokenData.workspace_name,
            id: tokenData.workspace_id,
            botId: tokenData.bot_id,
          },
          error: null,
        }),

      disconnect: () =>
        set({
          isConnected: false,
          accessToken: null,
          workspaceInfo: null,
          selectedPages: [],
          availablePages: [],
          databases: [],
          selectedDatabaseId: null,
          error: null,
        }),

      // Actions - 페이지 관리 (feature 기반)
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

      // Actions - 데이터베이스 관리 (dev 기반)
      setDatabases: (databases) => set({ databases }),

      selectDatabase: (databaseId) => set({ selectedDatabaseId: databaseId }),

      // Actions - UI 상태
      setLoadingPages: (isLoading) => set({ isLoadingPages: isLoading }),

      setError: (error) => set({ error }),

      completeOnboarding: () => set({ hasCompletedOnboarding: true }),

      // Actions - 동기화 관리
      startSync: (taskId, total) =>
        set({
          syncStatus: "pending",
          syncTaskId: taskId,
          syncProgress: 0,
          syncTotal: total,
          syncError: null,
        }),

      updateSyncProgress: (status, progress, total = null, error = null) =>
        set((state) => ({
          syncStatus: status,
          syncProgress: progress,
          syncTotal: total !== null ? total : state.syncTotal,
          syncError: error,
        })),

      clearSync: () =>
        set({
          syncStatus: null,
          syncTaskId: null,
          syncProgress: 0,
          syncTotal: 0,
          syncError: null,
        }),

      isSyncing: () => {
        const { syncStatus } = get();
        return syncStatus === "processing" || syncStatus === "pending";
      },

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

      // Getters (dev 기반)
      getAccessToken: () => get().accessToken,
      getSelectedDatabase: () => {
        const state = get();
        return state.databases.find((db) => db.id === state.selectedDatabaseId);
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
        selectedDatabaseId: state.selectedDatabaseId,
        hasCompletedOnboarding: state.hasCompletedOnboarding,
      }),
      skipHydration: true, // SSR hydration 문제 방지
    }
  )
);
