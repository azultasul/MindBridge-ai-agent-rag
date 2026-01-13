"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useNotionStore } from "@/stores/notionStore";
import { useHydration } from "@/hooks/useHydration";
import { useNotionAuth } from "@/hooks/useNotionAuth";
import { syncAllNotionPages } from "@/lib/notionApi";

export default function ConnectPage() {
  const router = useRouter();
  const isHydrated = useHydration(useNotionStore);
  const isConnected = useNotionStore((state) => state.isConnected);
  const startSync = useNotionStore((state) => state.startSync);
  const { connect } = useNotionAuth();
  const [isConnecting, setIsConnecting] = useState(false);

  useEffect(() => {
    if (isHydrated && isConnected) {
      router.replace("/analyze");
    }
  }, [isHydrated, isConnected, router]);

  if (!isHydrated) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-black">
        <div className="h-10 w-10 animate-spin rounded-full border-4 border-white/20 border-t-violet-500" />
      </main>
    );
  }

  return (
    <main className="flex min-h-screen flex-col items-center justify-center bg-black px-4">
      <div className="w-full max-w-lg space-y-8 text-center">
        {/* 로고 및 타이틀 */}
        <div className="space-y-4">
          <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-500 to-violet-600 shadow-lg shadow-violet-500/30">
            <svg
              className="h-12 w-12 text-white"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
              strokeWidth={1.5}
            >
              {/* 다리 상판 */}
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M1 17h22"
              />
              {/* 왼쪽 타워 */}
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M5 17V6"
              />
              {/* 오른쪽 타워 */}
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M19 17V6"
              />
              {/* 메인 케이블 */}
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M1 11c1.5-3 2.5-5 4-5s2.5 2 7 3.5c4.5-1.5 5.5-3.5 7-3.5s2.5 2 4 5"
              />
              {/* 수직 케이블들 */}
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M7 8.5v8.5M9 9.5v7.5M11 10.5v6.5M13 10.5v6.5M15 9.5v7.5M17 8.5v8.5"
              />
            </svg>
          </div>
          <h1 className="bg-gradient-to-r from-blue-400 to-violet-400 bg-clip-text text-4xl font-bold text-transparent">
            MindBridge
          </h1>
          <p className="text-lg text-slate-300">
            AI 기반 영상 분석 및 지식 관리 서비스
          </p>
        </div>

        {/* 설명 카드 */}
        <div className="rounded-2xl border border-white/10 bg-white/5 p-6 backdrop-blur-lg">
          <h2 className="mb-4 text-xl font-semibold text-white">
            시작하기 전에
          </h2>
          <p className="mb-6 text-sm leading-relaxed text-slate-350">
            MindBridge는 YouTube 영상을 분석하고 핵심 내용을 Notion에
            저장합니다. <br />
            서비스를 이용하려면 먼저 Notion 계정을 연결해주세요.
          </p>

          <div className="space-y-3 text-left">
            <div className="flex items-center gap-3">
              <div className="flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-500 to-violet-600 text-xs font-bold text-white">
                1
              </div>
              <p className="text-sm text-slate-300">
                YouTube 영상 URL을 입력하면 AI가 자동으로 분석합니다
              </p>
            </div>
            <div className="flex items-center gap-3">
              <div className="flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-500 to-violet-600 text-xs font-bold text-white">
                2
              </div>
              <p className="text-sm text-slate-300">
                영상 요약과 핵심 키워드를 즉시 확인할 수 있습니다
              </p>
            </div>
            <div className="flex items-center gap-3">
              <div className="flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-500 to-violet-600 text-xs font-bold text-white">
                3
              </div>
              <p className="text-sm text-slate-300">
                AI 챗봇에게 영상 내용에 대해 질문하고 답변을 받으세요
              </p>
            </div>
          </div>
        </div>

        {/* 연결 버튼 */}
        <button
          onClick={async () => {
            setIsConnecting(true);
            try {
              const { accessToken } = await connect();

              // OAuth 성공 후 전체 페이지 동기화 시작
              if (accessToken) {
                try {
                  const { taskId } = await syncAllNotionPages(accessToken);
                  startSync(taskId, 0); // total은 나중에 업데이트됨
                } catch (syncError) {
                  console.error("동기화 시작 실패:", syncError);
                  // 동기화 실패해도 연결은 성공 처리
                }
              }
            } catch (error) {
              console.error("Notion 연결 실패:", error);
            } finally {
              setIsConnecting(false);
            }
          }}
          disabled={isConnecting}
          className="group relative w-full overflow-hidden rounded-xl bg-gradient-to-r from-blue-500 to-violet-600 px-8 py-4 font-semibold text-white shadow-lg shadow-violet-500/30 transition-all hover:shadow-xl hover:shadow-violet-500/40 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <span className="relative z-10 flex items-center justify-center gap-2">
            {isConnecting ? (
              <>
                <span className="h-5 w-5 animate-spin rounded-full border-2 border-white/50 border-t-white" />
                연결 중...
              </>
            ) : (
              <>
                <svg
                  className="h-5 w-5"
                  fill="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path d="M4 4h10v10H4V4zm12 0h4v4h-4V4zm0 6h4v4h-4v-4zm0 6h4v4h-4v-4zm-6 0h4v4h-4v-4zm-6 0h4v4H4v-4z" />
                </svg>
                Notion 계정 연결하기
              </>
            )}
          </span>
          <div className="absolute inset-0 -z-0 bg-gradient-to-r from-blue-600 to-violet-700 opacity-0 transition-opacity group-hover:opacity-100" />
        </button>

        <p className="text-xs text-slate-500">
          연결 시 Notion 워크스페이스의 페이지 읽기/쓰기 권한이 필요합니다
        </p>
      </div>
    </main>
  );
}
