"use client";

import { useNotionSync } from "@/hooks/useNotionSync";

/**
 * 전역 동기화 상태 표시 컴포넌트
 *
 * 화면 상단에 고정되어 노션 동기화 상태를 표시합니다.
 * - pending/processing: 동기화 중 (blue, pulsing)
 * - completed: 완료 (green, 5초 후 사라짐)
 * - failed: 실패 (red, 닫기 버튼)
 */
export default function GlobalSyncIndicator() {
  const { syncStatus, syncProgress, syncTotal, syncError, clearSync } =
    useNotionSync();

  if (!syncStatus) {
    return null;
  }

  return (
    <div className="fixed left-0 right-0 top-0 z-50 flex justify-center p-4 pointer-events-none">
      <div className="pointer-events-auto">
        {/* Processing */}
        {(syncStatus === "pending" || syncStatus === "processing") && (
          <div className="flex items-center gap-3 rounded-full border border-blue-500/30 bg-blue-950/90 px-4 py-2 shadow-lg shadow-blue-500/20 backdrop-blur-sm">
            <div className="h-2 w-2 animate-pulse rounded-full bg-blue-400" />
            <span className="text-sm font-medium text-blue-100">
              노션 동기화 중...
            </span>
            <span className="text-sm text-blue-300">
              {syncProgress}/{syncTotal || "?"}
            </span>
          </div>
        )}

        {/* Completed */}
        {syncStatus === "completed" && (
          <div className="flex items-center gap-3 rounded-full border border-green-500/30 bg-green-950/90 px-4 py-2 shadow-lg shadow-green-500/20 backdrop-blur-sm">
            <div className="h-2 w-2 rounded-full bg-green-400" />
            <span className="text-sm font-medium text-green-100">
              노션 동기화 완료!
            </span>
            <span className="text-sm text-green-300">
              {syncTotal}개 페이지
            </span>
          </div>
        )}

        {/* Failed */}
        {syncStatus === "failed" && (
          <div className="flex items-center gap-3 rounded-full border border-red-500/30 bg-red-950/90 px-4 py-2 shadow-lg shadow-red-500/20 backdrop-blur-sm">
            <div className="h-2 w-2 rounded-full bg-red-400" />
            <span className="text-sm font-medium text-red-100">
              동기화 실패
            </span>
            <span className="max-w-[200px] truncate text-sm text-red-300">
              {syncError || "알 수 없는 오류"}
            </span>
            <button
              onClick={clearSync}
              className="ml-1 rounded-full p-1 text-red-300 hover:bg-red-800/50 hover:text-red-100"
            >
              <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
