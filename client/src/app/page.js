"use client";

import { useEffect, useState } from "react";
import { useNotionStore } from "@/stores/notionStore";
import UrlInput from "@/components/video/UrlInput";
import VideoInfo from "@/components/video/VideoInfo";
import ChatWindow from "@/components/chat/ChatWindow";
import NotionConnectButton from "@/components/notion/NotionConnectButton";
import OnboardingModal from "@/components/notion/OnboardingModal";

export default function Home() {
  const hasCompletedOnboarding = useNotionStore(
    (state) => state.hasCompletedOnboarding
  );
  const [showOnboarding, setShowOnboarding] = useState(false);

  useEffect(() => {
    // 첫 방문 시 온보딩 모달 표시
    if (!hasCompletedOnboarding) {
      setShowOnboarding(true);
    }
  }, [hasCompletedOnboarding]);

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
            <NotionConnectButton />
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
