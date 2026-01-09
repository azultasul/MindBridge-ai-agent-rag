"use client";

import UrlInput from "@/components/video/UrlInput";
import VideoInfo from "@/components/video/VideoInfo";
import ChatWindow from "@/components/chat/ChatWindow";

export default function Home() {
  return (
    <main className="min-h-screen bg-slate-50">
      {/* 헤더 */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-4">
          <h1 className="text-xl font-bold text-slate-900">MindBridge</h1>
          <p className="text-sm text-slate-500">
            YouTube 영상을 분석하고 AI와 대화하세요
          </p>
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
