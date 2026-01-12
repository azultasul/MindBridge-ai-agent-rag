import { create } from "zustand";
import { persist } from "zustand/middleware";

export const useNotionStore = create(
  persist(
    (set, get) => ({
      // 인증 상태
      accessToken: null,
      workspaceName: null,
      workspaceId: null,
      isConnected: false,

      // 데이터베이스 목록
      databases: [],
      selectedDatabaseId: null,

      // Actions
      setToken: (tokenData) =>
        set({
          accessToken: tokenData.access_token,
          workspaceName: tokenData.workspace_name,
          workspaceId: tokenData.workspace_id,
          isConnected: true,
        }),

      disconnect: () =>
        set({
          accessToken: null,
          workspaceName: null,
          workspaceId: null,
          isConnected: false,
          databases: [],
          selectedDatabaseId: null,
        }),

      setDatabases: (databases) => set({ databases }),

      selectDatabase: (databaseId) => set({ selectedDatabaseId: databaseId }),

      // Getters
      getAccessToken: () => get().accessToken,
      getSelectedDatabase: () => {
        const state = get();
        return state.databases.find((db) => db.id === state.selectedDatabaseId);
      },
    }),
    {
      name: "notion-storage",
      partialize: (state) => ({
        accessToken: state.accessToken,
        workspaceName: state.workspaceName,
        workspaceId: state.workspaceId,
        isConnected: state.isConnected,
        selectedDatabaseId: state.selectedDatabaseId,
      }),
    }
  )
);
