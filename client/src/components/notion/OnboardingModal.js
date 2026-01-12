"use client";

import { useState } from "react";
import { useNotionStore } from "@/stores/notionStore";
import { useNotionAuth } from "@/hooks/useNotionAuth";
import { syncAllNotionPages } from "@/lib/notionApi";

export default function OnboardingModal({ onComplete }) {
  const [step, setStep] = useState("choice"); // 'choice' | 'connecting'
  const { connect } = useNotionAuth();
  const completeOnboarding = useNotionStore((state) => state.completeOnboarding);
  const accessToken = useNotionStore((state) => state.accessToken);
  const startSync = useNotionStore((state) => state.startSync);

  const handleConnectNotion = async () => {
    setStep("connecting");
    try {
      await connect();

      // OAuth 성공 후 바로 전체 페이지 동기화 시작
      const token = useNotionStore.getState().accessToken;
      if (token) {
        try {
          const { taskId } = await syncAllNotionPages(token);
          useNotionStore.getState().startSync(taskId, 0); // total은 나중에 업데이트됨
        } catch (syncError) {
          console.error("동기화 시작 실패:", syncError);
          // 동기화 실패해도 온보딩은 완료 처리
        }
      }

      // 온보딩 완료
      completeOnboarding();
      onComplete();
    } catch (error) {
      console.error("Notion 연결 실패:", error);
      setStep("choice");
    }
  };

  const handleSkipNotion = () => {
    completeOnboarding();
    onComplete();
  };

  // Step 2: OAuth 연결 중
  if (step === "connecting") {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50">
        <div className="rounded-lg bg-white p-8 text-center">
          <div className="mx-auto h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" />
          <p className="mt-4 text-slate-600">Notion에 연결하는 중...</p>
        </div>
      </div>
    );
  }

  // Step 1: Notion 연결 선택
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="w-full max-w-md rounded-lg bg-white p-8">
        <div className="mb-6 text-center">
          <h2 className="text-2xl font-bold text-slate-900">
            MindBridge에 오신 것을 환영합니다!
          </h2>
          <p className="mt-2 text-slate-600">
            YouTube 영상을 분석하고 AI와 대화하세요.
          </p>
          <p className="mt-1 text-sm text-slate-500">
            Notion을 연결하면 모든 페이지가 자동으로 동기화됩니다.
          </p>
        </div>

        <div className="space-y-3">
          <button
            onClick={handleConnectNotion}
            className="w-full rounded-lg bg-slate-900 px-6 py-3 font-medium text-white hover:bg-slate-800"
          >
            Notion 연결하기
          </button>
          <button
            onClick={handleSkipNotion}
            className="w-full rounded-lg border border-slate-300 bg-white px-6 py-3 font-medium text-slate-700 hover:bg-slate-50"
          >
            나중에 연결하기
          </button>
        </div>

        <p className="mt-4 text-center text-xs text-slate-500">
          나중에 언제든 연결할 수 있습니다.
        </p>
      </div>
    </div>
  );
}
