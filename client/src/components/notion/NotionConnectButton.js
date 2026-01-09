"use client";

import { useState } from "react";
import { useNotionAuth } from "@/hooks/useNotionAuth";
import { useNotionStore } from "@/stores/notionStore";
import NotionPageSelector from "./NotionPageSelector";

export default function NotionConnectButton() {
  const { connect, disconnect, isConnected, workspaceInfo } = useNotionAuth();
  const selectedPages = useNotionStore((state) => state.selectedPages);
  const [isConnecting, setIsConnecting] = useState(false);
  const [showPageSelector, setShowPageSelector] = useState(false);

  const handleConnect = async () => {
    setIsConnecting(true);
    try {
      await connect();
    } catch (error) {
      console.error("Notion 연결 실패:", error);
      // 에러는 store의 error 상태로 관리됨
    } finally {
      setIsConnecting(false);
    }
  };

  const handleOpenPageSelector = () => {
    setShowPageSelector(true);
  };

  const handleClosePageSelector = () => {
    setShowPageSelector(false);
  };

  if (isConnected) {
    return (
      <>
        {/* 페이지 선택 모달 */}
        {showPageSelector && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
            <div className="w-full max-w-3xl rounded-lg bg-white p-8">
              <NotionPageSelector onComplete={handleClosePageSelector} />
            </div>
          </div>
        )}

        {/* 연결 상태 표시 */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-1.5">
            <div className="h-2 w-2 rounded-full bg-green-500" />
            <span className="text-sm text-slate-700">
              {workspaceInfo?.name || "Notion 연결됨"}
            </span>
          </div>

          {/* 페이지 선택 버튼 */}
          <button
            onClick={handleOpenPageSelector}
            className="rounded-lg border border-blue-300 bg-blue-50 px-4 py-2 text-sm font-medium text-blue-700 hover:bg-blue-100"
          >
            페이지 선택 ({selectedPages.length})
          </button>

          <button
            onClick={disconnect}
            className="text-sm text-slate-500 hover:text-slate-700"
          >
            연결 해제
          </button>
        </div>
      </>
    );
  }

  return (
    <button
      onClick={handleConnect}
      disabled={isConnecting}
      className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
    >
      {isConnecting ? "연결 중..." : "Notion 연결"}
    </button>
  );
}
