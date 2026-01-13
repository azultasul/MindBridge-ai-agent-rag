"use client";

import SyncProgressIndicator from "@/components/notion/SyncProgressIndicator";

export default function Header({ workspaceInfo, onNewAnalysis }) {
  return (
    <header className="flex-shrink-0 border-b border-white/10 bg-white/5 backdrop-blur-lg">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
        <h1 className="bg-gradient-to-r from-blue-400 to-violet-400 bg-clip-text text-xl font-bold text-transparent">
          MindBridge
        </h1>
        <div className="flex items-center gap-4">
          {onNewAnalysis && (
            <button
              onClick={onNewAnalysis}
              className="rounded-lg border border-white/20 bg-white/5 px-3 py-1.5 text-sm text-slate-300 transition-colors hover:bg-white/10 hover:text-white"
            >
              새 영상 분석
            </button>
          )}
          <div className="flex items-center gap-3">
            <SyncProgressIndicator />
            {workspaceInfo && (
              <div className="flex items-center gap-2 rounded-lg bg-white/10 px-3 py-1.5 text-sm text-white">
                <div className="h-2 w-2 rounded-full bg-green-400" />
                <span>{workspaceInfo.name}</span>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
