"use client";

import { useEffect } from "react";
import { useSearchParams } from "next/navigation";

export default function NotionCallbackPage() {
  const searchParams = useSearchParams();

  useEffect(() => {
    const code = searchParams.get("code");
    const error = searchParams.get("error");

    if (window.opener) {
      if (error) {
        // OAuth 에러 발생
        window.opener.postMessage(
          {
            type: "NOTION_OAUTH_ERROR",
            error: error,
          },
          window.location.origin
        );
      } else if (code) {
        // OAuth 성공
        window.opener.postMessage(
          {
            type: "NOTION_OAUTH_SUCCESS",
            code: code,
          },
          window.location.origin
        );
      }
    }
  }, [searchParams]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50">
      <div className="text-center">
        <div className="mx-auto h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" />
        <p className="mt-4 text-slate-600">Notion 연결을 완료하는 중...</p>
        <p className="mt-2 text-sm text-slate-500">
          이 창은 자동으로 닫힙니다.
        </p>
      </div>
    </div>
  );
}
