"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useNotionStore } from "@/stores/notionStore";
import { useAnalysisStore } from "@/stores/analysisStore";
import { useHydration } from "@/hooks/useHydration";
import { useVideoAnalysis } from "@/hooks/useVideoAnalysis";
import SyncProgressIndicator from "@/components/notion/SyncProgressIndicator";

const YOUTUBE_REGEX =
  /^(https?:\/\/)?(www\.)?(youtube\.com\/watch\?v=|youtu\.be\/)[\w-]+/;

export default function AnalyzePage() {
  const router = useRouter();
  const isHydrated = useHydration(useNotionStore);
  const isConnected = useNotionStore((state) => state.isConnected);
  const workspaceInfo = useNotionStore((state) => state.workspaceInfo);
  const metadata = useAnalysisStore((state) => state.metadata);
  const isAnalyzing = useAnalysisStore((state) => state.isAnalyzing);
  const error = useAnalysisStore((state) => state.error);

  const { analyze } = useVideoAnalysis();

  const [url, setUrl] = useState("");
  const [validationError, setValidationError] = useState("");

  // 연결 안 되어 있으면 connect 페이지로
  useEffect(() => {
    if (isHydrated && !isConnected) {
      router.replace("/connect");
    }
  }, [isHydrated, isConnected, router]);

  // 분석 완료되면 video 페이지로
  useEffect(() => {
    if (metadata) {
      router.push("/video");
    }
  }, [metadata, router]);

  const handleSubmit = (e) => {
    e.preventDefault();
    setValidationError("");

    if (!url.trim()) {
      setValidationError("URL을 입력해주세요.");
      return;
    }

    if (!YOUTUBE_REGEX.test(url)) {
      setValidationError("유효한 YouTube URL을 입력해주세요.");
      return;
    }

    analyze(url);
  };

  if (!isHydrated) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-black">
        <div className="h-10 w-10 animate-spin rounded-full border-4 border-white/20 border-t-violet-500" />
      </main>
    );
  }

  // 분석 중 화면
  if (isAnalyzing) {
    return (
      <main className="flex min-h-screen flex-col bg-black">
        <Header workspaceInfo={workspaceInfo} />
        <div className="flex flex-1 flex-col items-center justify-center px-4">
          <div className="w-full max-w-md space-y-6 text-center">
            <div className="mx-auto h-16 w-16 animate-spin rounded-full border-4 border-white/20 border-t-violet-500" />
            <div className="space-y-2">
              <h2 className="text-2xl font-bold text-white">영상 분석 중...</h2>
              <p className="text-slate-300">
                AI가 영상의 내용을 분석하고 있습니다.
              </p>
              <p className="text-sm text-slate-400">
                영상 길이에 따라 2~4분 정도 소요될 수 있습니다.
              </p>
            </div>
            <div className="mx-auto h-1 w-48 overflow-hidden rounded-full bg-white/10">
              <div className="h-full w-1/2 animate-pulse rounded-full bg-gradient-to-r from-blue-500 to-violet-500" />
            </div>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main className="flex min-h-screen flex-col bg-black">
      <Header workspaceInfo={workspaceInfo} />

      <div className="flex flex-1 flex-col items-center justify-center px-4">
        <div className="w-full max-w-2xl space-y-8 text-center">
          {/* 환영 메시지 */}
          <div className="space-y-4">
            <h1 className="text-4xl font-bold text-white">
              어떤 영상을 분석할까요?
            </h1>
            <p className="text-lg text-slate-300">
              YouTube 영상 URL을 입력하면 AI가 자동으로 내용을 분석하고
              <br />
              핵심 요약과 인사이트를 제공합니다.
            </p>
          </div>

          {/* URL 입력 폼 */}
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="relative">
              <input
                type="text"
                value={url}
                onChange={(e) => {
                  setUrl(e.target.value);
                  setValidationError("");
                }}
                placeholder="https://www.youtube.com/watch?v=..."
                className="w-full rounded-xl border border-white/20 bg-white/10 px-6 py-4 text-lg text-white outline-none placeholder:text-slate-500 focus:border-violet-500 focus:ring-2 focus:ring-violet-500/50"
              />
              {url && (
                <button
                  type="button"
                  onClick={() => setUrl("")}
                  className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white"
                >
                  <svg
                    className="h-5 w-5"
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
              )}
            </div>

            {(validationError || error) && (
              <p className="text-sm text-red-400">{validationError || error}</p>
            )}

            <button
              type="submit"
              disabled={!url.trim()}
              className="w-full rounded-xl bg-gradient-to-r from-blue-500 to-violet-600 px-8 py-4 text-lg font-semibold text-white shadow-lg shadow-violet-500/30 transition-all hover:shadow-xl hover:shadow-violet-500/40 disabled:cursor-not-allowed disabled:opacity-50"
            >
              영상 분석하기
            </button>
          </form>

          {/* 기능 안내 */}
          <div className="grid grid-cols-1 gap-4 pt-8 sm:grid-cols-3">
            <FeatureCard
              icon={
                <svg
                  className="h-6 w-6"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                  />
                </svg>
              }
              title="스마트 요약"
              description="핵심 내용을 구조화된 형식으로 정리"
            />
            <FeatureCard
              icon={
                <svg
                  className="h-6 w-6"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z"
                  />
                </svg>
              }
              title="AI 챗봇"
              description="영상 내용에 대해 자유롭게 질문"
            />
            <FeatureCard
              icon={
                <svg
                  className="h-6 w-6"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-3m-1 4l-3 3m0 0l-3-3m3 3V4"
                  />
                </svg>
              }
              title="Notion 저장"
              description="분석 결과를 Notion에 바로 저장"
            />
          </div>
        </div>
      </div>
    </main>
  );
}

function Header({ workspaceInfo }) {
  return (
    <header className="flex-shrink-0 border-b border-white/10 bg-white/5 backdrop-blur-lg">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
        <h1 className="bg-gradient-to-r from-blue-400 to-violet-400 bg-clip-text text-xl font-bold text-transparent">
          MindBridge
        </h1>
        <div className="flex items-center gap-3">
          <SyncProgressIndicator />
          {workspaceInfo && (
            <div className="flex items-center gap-2 rounded-lg bg-white/10 px-3 py-2 text-sm text-white">
              <div className="h-2 w-2 rounded-full bg-green-400" />
              <span>{workspaceInfo.name}</span>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}

function FeatureCard({ icon, title, description }) {
  return (
    <div className="rounded-xl border border-white/10 bg-white/5 p-4 text-left backdrop-blur-sm">
      <div className="mb-2 inline-flex rounded-lg bg-gradient-to-br from-blue-500/20 to-violet-500/20 p-2 text-violet-400">
        {icon}
      </div>
      <h3 className="mb-1 font-semibold text-white">{title}</h3>
      <p className="text-sm text-slate-400">{description}</p>
    </div>
  );
}
