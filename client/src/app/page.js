"use client";

import { useEffect, useState } from "react";
import { useNotionStore } from "@/stores/notionStore";
import { useAnalysisStore } from "@/stores/analysisStore";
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
  const hasCompletedOnboarding = useNotionStore(
    (state) => state.hasCompletedOnboarding
  );
  const isConnected = useNotionStore((state) => state.isConnected);
  const workspaceInfo = useNotionStore((state) => state.workspaceInfo);

  // 분석 결과 확인 (metadata가 있으면 분석 완료)
  const metadata = useAnalysisStore((state) => state.metadata);
  const keywords = useAnalysisStore((state) => state.keywords);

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
    <main className="flex h-screen flex-col overflow-hidden bg-slate-50">
      {/* 온보딩 모달 */}
      {showOnboarding && (
        <OnboardingModal onComplete={() => setShowOnboarding(false)} />
      )}

      {/* 헤더 */}
      <header className="flex-shrink-0 border-b border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-2">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-xl font-bold text-slate-900">MindBridge</h1>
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
      <div className="mx-auto flex min-h-0 w-full max-w-7xl flex-1 flex-col px-4 py-4">
        {/* URL 입력 - 분석 전에만 표시 */}
        {!metadata && (
          <div className="mb-4 flex-shrink-0">
            <UrlInput />
          </div>
        )}

        {/* Split View */}
        <div className="grid min-h-0 flex-1 grid-cols-1 gap-4 lg:grid-cols-2">
          {/* 좌측: 영상 정보 */}
          <div className="flex min-h-0 flex-col">
            <VideoInfo />
          </div>

          {/* 우측: 키워드 + 챗봇 */}
          <div className="flex min-h-0 flex-col gap-4">
            {/* 키워드 */}
            {keywords?.length > 0 && (
              <div className="flex-shrink-0 rounded-lg border border-slate-200 bg-white p-4">
                <div className="flex flex-wrap gap-2">
                  {keywords.map((keyword, idx) => (
                    <span
                      key={idx}
                      className="rounded-full bg-blue-100 px-3 py-1 text-sm text-blue-700"
                    >
                      {keyword}
                    </span>
                  ))}
                </div>
              </div>
            )}
            {/* 챗봇 */}
            <div className="min-h-0 flex-1">
              <ChatWindow />
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
