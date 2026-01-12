"use client";

import { useEffect, useState } from "react";
import { useNotionStore } from "@/stores/notionStore";
import { useHydration } from "@/hooks/useHydration";
import UrlInput from "@/components/video/UrlInput";
import VideoInfo from "@/components/video/VideoInfo";
import ChatWindow from "@/components/chat/ChatWindow";
import OnboardingModal from "@/components/notion/OnboardingModal";
import SyncProgressIndicator from "@/components/notion/SyncProgressIndicator";

export default function Home() {
  // Hydration 완료 전까지는 기본값 사용
  const isHydrated = useHydration(useNotionStore);

  // 개별 selector 사용 (객체 반환 대신)
  const hasCompletedOnboarding = useNotionStore((state) => state.hasCompletedOnboarding);
  const isConnected = useNotionStore((state) => state.isConnected);
  const workspaceInfo = useNotionStore((state) => state.workspaceInfo);

  const [showOnboarding, setShowOnboarding] = useState(false);

  useEffect(() => {
    // hydration이 완료된 후에만 온보딩 체크
    if (isHydrated && !hasCompletedOnboarding) {
      setShowOnboarding(true);
    }
  }, [isHydrated, hasCompletedOnboarding]);

  // Hydration 전에는 로딩 상태 표시 (선택사항)
  if (!isHydrated) {
    return (
      <main className="min-h-screen bg-slate-50">
        <div className="flex min-h-screen items-center justify-center">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" />
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-slate-50">
      {/* 온보딩 모달 */}
      {showOnboarding && (
        <OnboardingModal onComplete={() => setShowOnboarding(false)} />
      )}

      {/* 헤더 */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-xl font-bold text-slate-900">MindBridge</h1>
              <p className="text-sm text-slate-500">
                YouTube 영상을 분석하고 AI와 대화하세요
              </p>
            </div>
            <div className="flex items-center gap-3">
              <SyncProgressIndicator />
              {isConnected && workspaceInfo && (
                <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2">
                  <div className="h-2 w-2 rounded-full bg-green-600" />
                  <span className="text-sm text-slate-700">
                    Notion: {workspaceInfo.name}
                  </span>
                </div>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* 메인 컨텐츠 */}
      <div className="mx-auto max-w-7xl px-4 py-6">
        {/* URL 입력 */}
        <div className="mb-6">
          <UrlInput />
        </div>

        {/* Split View */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {/* 좌측: 영상 정보 */}
          <div>
            <VideoInfo />
          </div>

          {/* 우측: 챗봇 */}
          <div className="h-[600px]">
            <ChatWindow />
          </div>
        </div>
      </div>
    </main>
  );
}
