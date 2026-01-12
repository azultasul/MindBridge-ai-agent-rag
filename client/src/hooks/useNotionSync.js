import { useEffect, useRef } from "react";
import { useNotionStore } from "@/stores/notionStore";
import { getSyncStatus } from "@/lib/notionApi";

/**
 * 노션 페이지 동기화 상태를 polling으로 추적하는 훅
 *
 * - syncTaskId가 있고 isSyncing()이 true일 때만 polling 시작
 * - 2초마다 상태 조회
 * - 완료/실패 시 polling 중지
 * - 완료 시 5초 후 자동으로 상태 초기화
 * - 5분 타임아웃 (서버 재시작 등의 경우)
 */
export function useNotionSync() {
  // 개별 selector 사용 (객체 반환 대신)
  const syncStatus = useNotionStore((state) => state.syncStatus);
  const syncTaskId = useNotionStore((state) => state.syncTaskId);
  const syncProgress = useNotionStore((state) => state.syncProgress);
  const syncTotal = useNotionStore((state) => state.syncTotal);
  const syncError = useNotionStore((state) => state.syncError);
  const clearSync = useNotionStore((state) => state.clearSync);

  const pollIntervalRef = useRef(null);
  const timeoutRef = useRef(null);

  useEffect(() => {
    // 동기화 중이 아니면 polling 중지
    const isCurrentlySyncing = syncStatus === "processing" || syncStatus === "pending";

    if (!isCurrentlySyncing || !syncTaskId) {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
        pollIntervalRef.current = null;
      }
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
        timeoutRef.current = null;
      }
      return;
    }

    // Polling 시작 (2초마다)
    pollIntervalRef.current = setInterval(async () => {
      try {
        const { status, progress, total, error } = await getSyncStatus(syncTaskId);

        // Store에서 직접 함수 가져오기 (total도 전달)
        useNotionStore.getState().updateSyncProgress(status, progress, total, error);

        // 완료 또는 실패 시 polling 중지
        if (status === "completed" || status === "failed") {
          if (pollIntervalRef.current) {
            clearInterval(pollIntervalRef.current);
            pollIntervalRef.current = null;
          }

          // 완료 시 5초 후 자동으로 상태 초기화
          if (status === "completed") {
            setTimeout(() => {
              useNotionStore.getState().clearSync();
            }, 5000);
          }
        }
      } catch (error) {
        console.error("Failed to poll sync status:", error);
        // 에러 발생해도 계속 polling (네트워크 일시 오류 가능)
      }
    }, 2000);

    // 5분 타임아웃 (서버 재시작 등으로 task가 사라진 경우)
    timeoutRef.current = setTimeout(() => {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
        pollIntervalRef.current = null;
      }
      useNotionStore.getState().updateSyncProgress("failed", syncProgress, null, "동기화 시간 초과");
    }, 5 * 60 * 1000);

    // Cleanup
    return () => {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
      }
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, [syncTaskId, syncStatus, syncProgress]); // 함수들은 의존성에서 제거

  // isSyncing을 값으로 계산 (매번 새로운 함수 참조 방지)
  const isCurrentlySyncing = syncStatus === "processing" || syncStatus === "pending";

  return {
    syncStatus,
    syncProgress,
    syncTotal,
    syncError,
    isSyncing: isCurrentlySyncing,
    clearSync,
  };
}
