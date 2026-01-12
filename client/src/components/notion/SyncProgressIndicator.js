"use client";

import { useNotionSync } from "@/hooks/useNotionSync";

/**
 * 노션 페이지 동기화 진행률을 헤더에 표시하는 컴포넌트
 *
 * 4가지 상태:
 * - pending/processing: 동기화 중 (blue, pulsing)
 * - completed: 완료 (green)
 * - failed: 실패 (red, 닫기 버튼 포함)
 * - none: 표시 안 함
 */
export default function SyncProgressIndicator() {
  const { syncStatus, syncProgress, syncTotal, syncError, clearSync } =
    useNotionSync();

  if (!syncStatus) {
    return null;
  }

  // Processing
  if (syncStatus === "pending" || syncStatus === "processing") {
    return (
      <div className="flex items-center gap-2 rounded-lg border border-blue-200 bg-blue-50 px-3 py-2">
        <div className="h-2 w-2 animate-pulse rounded-full bg-blue-600" />
        <span className="text-sm text-blue-900">
          노션 페이지 동기화 중... {syncProgress}/{syncTotal}
        </span>
      </div>
    );
  }

  // Completed
  if (syncStatus === "completed") {
    return (
      <div className="flex items-center gap-2 rounded-lg border border-green-200 bg-green-50 px-3 py-2">
        <div className="h-2 w-2 rounded-full bg-green-600" />
        <span className="text-sm text-green-900">
          노션 동기화 완료! ({syncTotal}개)
        </span>
      </div>
    );
  }

  // Failed
  if (syncStatus === "failed") {
    return (
      <div className="flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2">
        <div className="h-2 w-2 rounded-full bg-red-600" />
        <span className="text-sm text-red-900">
          동기화 실패: {syncError || "알 수 없는 오류"}
        </span>
        <button
          onClick={clearSync}
          className="ml-2 text-xs text-red-700 underline hover:text-red-800"
        >
          닫기
        </button>
      </div>
    );
  }

  return null;
}
