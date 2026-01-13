"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useNotionStore } from "@/stores/notionStore";
import { useAnalysisStore } from "@/stores/analysisStore";
import { useChatStore } from "@/stores/chatStore";
import { useHydration } from "@/hooks/useHydration";
import Header from "@/components/layout/Header";
import VideoInfo from "@/components/video/VideoInfo";
import ChatWindow from "@/components/chat/ChatWindow";

export default function VideoPage() {
  const router = useRouter();
  const isHydrated = useHydration(useNotionStore);
  const isConnected = useNotionStore((state) => state.isConnected);
  const workspaceInfo = useNotionStore((state) => state.workspaceInfo);
  const metadata = useAnalysisStore((state) => state.metadata);
  const keywords = useAnalysisStore((state) => state.keywords);
  const reset = useAnalysisStore((state) => state.reset);
  const clearMessages = useChatStore((state) => state.clearMessages);
  const addMessage = useChatStore((state) => state.addMessage);
  const setPendingKeyword = useChatStore((state) => state.setPendingKeyword);

  // 연결 안 되어 있으면 connect 페이지로
  useEffect(() => {
    if (isHydrated && !isConnected) {
      router.replace("/connect");
    }
  }, [isHydrated, isConnected, router]);

  // 분석 데이터 없으면 analyze 페이지로
  useEffect(() => {
    if (isHydrated && isConnected && !metadata) {
      router.replace("/analyze");
    }
  }, [isHydrated, isConnected, metadata, router]);

  const handleNewAnalysis = () => {
    reset();
    clearMessages();
    router.push("/analyze");
  };

  const handleKeywordClick = (keyword) => {
    // 사용자 메시지 추가
    addMessage({ role: "user", content: `${keyword}에 대해 설명해줘.` });
    // 키워드 옵션 표시를 위해 pendingKeyword 설정
    setPendingKeyword(keyword);
  };

  if (!isHydrated || !metadata) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-black">
        <div className="h-10 w-10 animate-spin rounded-full border-4 border-white/20 border-t-violet-500" />
      </main>
    );
  }

  return (
    <main className="flex h-screen flex-col overflow-hidden bg-black text-white">
      <Header workspaceInfo={workspaceInfo} onNewAnalysis={handleNewAnalysis} />

      {/* 메인 컨텐츠 */}
      <div className="mx-auto flex min-h-0 w-full max-w-7xl flex-1 flex-col px-4 py-6">
        {/* 영상 + 채팅 그리드 */}
        <div className="grid min-h-0 flex-1 grid-cols-1 gap-6 lg:grid-cols-2">
          {/* 왼쪽: 영상 정보 */}
          <div className="flex min-h-0 flex-col rounded-2xl border border-white/10 bg-white/5 p-6 backdrop-blur-lg">
            <VideoInfo />
          </div>

          {/* 오른쪽: 키워드 + 채팅창 */}
          <div className="flex min-h-0 flex-col gap-4">
            {/* 키워드 섹션 */}
            {keywords?.length > 0 && (
              <div className="flex-shrink-0 rounded-2xl border border-white/10 bg-white/5 p-4 backdrop-blur-lg">
                <div className="flex flex-wrap gap-2">
                  {keywords.map((keyword, idx) => (
                    <button
                      key={idx}
                      onClick={() => handleKeywordClick(keyword)}
                      className="rounded-full bg-gradient-to-r from-blue-500/30 to-violet-600/30 px-3 py-1.5 text-sm font-medium text-white ring-1 ring-violet-500/50 transition-all hover:from-blue-500/50 hover:to-violet-600/50 hover:ring-violet-400"
                    >
                      {keyword}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* 채팅창 */}
            <div className="flex min-h-0 flex-1 flex-col">
              <ChatWindow />
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
