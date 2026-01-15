"use client";

import { useEffect, useRef } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { useNotionStore } from "@/stores/notionStore";
import {
  getSyncStatus,
  syncNotionPages,
  syncAllNotionPages,
  fetchPagesContent,
} from "@/lib/notionApi";

/**
 * 노션 페이지 동기화 상태를 polling으로 추적하는 훅
 *
 * - syncTaskId가 있고 isSyncing이 true일 때만 polling 시작
 * - 2초마다 상태 조회 (useQuery refetchInterval 사용)
 * - 완료/실패 시 polling 중지
 * - 5분 타임아웃
 */
export function useNotionSync() {
  const syncStatus = useNotionStore((state) => state.syncStatus);
  const syncTaskId = useNotionStore((state) => state.syncTaskId);
  const syncProgress = useNotionStore((state) => state.syncProgress);
  const syncTotal = useNotionStore((state) => state.syncTotal);
  const syncError = useNotionStore((state) => state.syncError);
  const clearSync = useNotionStore((state) => state.clearSync);
  const updateSyncProgress = useNotionStore((state) => state.updateSyncProgress);

  const timeoutRef = useRef(null);

  const isCurrentlySyncing = syncStatus === "processing" || syncStatus === "pending";

  // useQuery로 polling 구현
  const { data } = useQuery({
    queryKey: ["notion-sync-status", syncTaskId],
    queryFn: () => getSyncStatus(syncTaskId),
    enabled: !!syncTaskId && isCurrentlySyncing,
    refetchInterval: isCurrentlySyncing ? 2000 : false,
    refetchIntervalInBackground: false,
  });

  // 데이터가 변경되면 store 업데이트
  useEffect(() => {
    if (data) {
      const { status, progress, total, error } = data;
      updateSyncProgress(status, progress, total, error);
    }
  }, [data, updateSyncProgress]);

  // 5분 타임아웃 처리
  useEffect(() => {
    if (isCurrentlySyncing && syncTaskId) {
      timeoutRef.current = setTimeout(() => {
        updateSyncProgress("failed", syncProgress, syncTotal, "동기화 시간 초과");
      }, 5 * 60 * 1000);
    }

    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
        timeoutRef.current = null;
      }
    };
  }, [syncTaskId, isCurrentlySyncing, syncProgress, syncTotal, updateSyncProgress]);

  return {
    syncStatus,
    syncProgress,
    syncTotal,
    syncError,
    isSyncing: isCurrentlySyncing,
    clearSync,
  };
}

/**
 * 선택된 페이지 동기화 시작 mutation
 */
export function useSyncNotionPages() {
  const accessToken = useNotionStore((state) => state.accessToken);
  const startSync = useNotionStore((state) => state.startSync);

  return useMutation({
    mutationFn: (pageIds) => syncNotionPages(accessToken, pageIds),
    onSuccess: (data, variables) => {
      if (data.taskId) {
        startSync(data.taskId, variables.length);
      }
    },
  });
}

/**
 * 전체 페이지 동기화 시작 mutation
 */
export function useSyncAllNotionPages() {
  const accessToken = useNotionStore((state) => state.accessToken);
  const startSync = useNotionStore((state) => state.startSync);

  return useMutation({
    mutationFn: () => syncAllNotionPages(accessToken),
    onSuccess: (data) => {
      if (data.taskId) {
        startSync(data.taskId, 0);
      }
    },
  });
}

/**
 * 페이지 컨텐츠 가져오기 mutation
 */
export function useFetchPagesContent() {
  const accessToken = useNotionStore((state) => state.accessToken);
  const updatePagesContent = useNotionStore((state) => state.updatePagesContent);

  return useMutation({
    mutationFn: (pageIds) => fetchPagesContent(accessToken, pageIds),
    onSuccess: (data) => {
      if (data.success && data.pages?.length > 0) {
        updatePagesContent(data.pages);
      }
    },
  });
}
