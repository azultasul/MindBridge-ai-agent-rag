"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";

export default function NotionCallbackPage() {
  const searchParams = useSearchParams();
  const [status, setStatus] = useState("processing");
  const [error, setError] = useState(null);

  useEffect(() => {
    const handleCallback = () => {
      const errorParam = searchParams.get("error");
      const accessToken = searchParams.get("access_token");
      const workspaceName = searchParams.get("workspace_name");
      const workspaceId = searchParams.get("workspace_id");

      if (errorParam) {
        setStatus("error");
        setError(
          errorParam === "access_denied"
            ? "Notion 인증이 거부되었습니다."
            : errorParam
        );
        return;
      }

      if (!accessToken) {
        setStatus("error");
        setError("인증 정보가 없습니다.");
        return;
      }

      // 부모 창에 메시지 전송
      if (window.opener) {
        window.opener.postMessage(
          {
            type: "notion-auth-success",
            tokenData: {
              access_token: accessToken,
              workspace_name: workspaceName || "",
              workspace_id: workspaceId || "",
            },
          },
          window.location.origin
        );
      }

      setStatus("success");

      // 성공 후 창 자동 닫기
      setTimeout(() => {
        window.close();
      }, 1500);
    };

    handleCallback();
  }, [searchParams]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50">
      <div className="w-full max-w-sm rounded-lg bg-white p-6 shadow-lg text-center">
        {status === "processing" && (
          <>
            <div className="mx-auto mb-4 h-8 w-8 animate-spin rounded-full border-2 border-slate-300 border-t-slate-600" />
            <h2 className="text-lg font-semibold text-slate-900">
              Notion 연결 중...
            </h2>
            <p className="mt-2 text-sm text-slate-500">잠시만 기다려주세요.</p>
          </>
        )}

        {status === "success" && (
          <>
            <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-green-100">
              <svg
                className="h-6 w-6 text-green-600"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M5 13l4 4L19 7"
                />
              </svg>
            </div>
            <h2 className="text-lg font-semibold text-slate-900">
              연결 완료!
            </h2>
            <p className="mt-2 text-sm text-slate-500">
              창이 자동으로 닫힙니다.
            </p>
          </>
        )}

        {status === "error" && (
          <>
            <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-red-100">
              <svg
                className="h-6 w-6 text-red-600"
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
            </div>
            <h2 className="text-lg font-semibold text-slate-900">연결 실패</h2>
            <p className="mt-2 text-sm text-red-600">{error}</p>
            <button
              onClick={() => window.close()}
              className="mt-4 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
            >
              창 닫기
            </button>
          </>
        )}
      </div>
    </div>
  );
}
