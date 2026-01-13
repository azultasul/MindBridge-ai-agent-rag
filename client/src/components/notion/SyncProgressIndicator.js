"use client";

import { useNotionSync } from "@/hooks/useNotionSync";

/**
 * 노션 연결 상태 및 동기화 진행률을 헤더에 표시하는 컴포넌트
 *
 * 상태별 표시:
 * - 동기화 중: "동기화 중 3/10" (파란색, 펄싱)
 * - 동기화 완료: "워크스페이스이름 · 10개 문서" (초록색)
 * - 동기화 실패: 에러 메시지 (빨간색)
 * - 연결만 됨: "워크스페이스이름" (초록색)
 */
export default function SyncProgressIndicator({ workspaceInfo }) {
  const { syncStatus, syncProgress, syncTotal, syncError, clearSync } =
    useNotionSync();

  // 동기화 중
  if (syncStatus === "pending" || syncStatus === "processing") {
    return (
      <div className="flex items-center gap-2 rounded-lg border border-blue-500/30 bg-blue-500/10 px-3 py-1.5">
        <div className="h-2 w-2 animate-pulse rounded-full bg-blue-400" />
        <span className="text-sm text-blue-300">
          노션 동기화 중 {syncProgress}/{syncTotal}
        </span>
      </div>
    );
  }

  // 동기화 실패
  if (syncStatus === "failed") {
    return (
      <div className="flex items-center gap-2 rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-1.5">
        <div className="h-2 w-2 rounded-full bg-red-400" />
        <span className="max-w-[150px] truncate text-sm text-red-300">
          {syncError || "동기화 실패"}
        </span>
        <button
          onClick={clearSync}
          className="ml-1 rounded p-0.5 text-red-400 hover:bg-red-500/20 hover:text-red-300"
        >
          <svg
            className="h-3.5 w-3.5"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M6 18L18 6M6 6l12 12"
            />
          </svg>
        </button>
      </div>
    );
  }

  // 워크스페이스 연결됨 (동기화 완료 또는 연결만 된 상태)
  if (workspaceInfo) {
    return (
      <div className="flex items-center gap-2 rounded-lg bg-white/10 px-3 py-1.5 text-sm text-white">
        <div className="h-2 w-2 rounded-full bg-green-400" />
        <span>{workspaceInfo.name}</span>
        {syncStatus === "completed" && syncTotal > 0 && (
          <span className="text-slate-400">· {syncTotal}개 문서</span>
        )}
      </div>
    );
  }

  return null;
}
