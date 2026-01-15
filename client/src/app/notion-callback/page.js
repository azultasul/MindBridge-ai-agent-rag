"use client";

import { useEffect, Suspense } from "react";
import { useSearchParams } from "next/navigation";

function NotionCallbackContent() {
  const searchParams = useSearchParams();

  useEffect(() => {
    const accessToken = searchParams.get("access_token");
    const workspaceName = searchParams.get("workspace_name");
    const workspaceId = searchParams.get("workspace_id");
    const error = searchParams.get("error");

    console.log("[Notion Callback] Received params:", {
      accessToken: accessToken ? "exists" : "missing",
      workspaceName,
      workspaceId,
      error,
    });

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
        // 메시지 전달 후 약간의 딜레이를 두고 창 닫기
        setTimeout(() => window.close(), 100);
      } else if (accessToken) {
        // OAuth 성공 - 서버가 이미 token 교환을 완료함
        window.opener.postMessage(
          {
            type: "NOTION_OAUTH_SUCCESS",
            accessToken: accessToken,
            workspaceInfo: {
              name: workspaceName || "",
              id: workspaceId || "",
            },
          },
          window.location.origin
        );
        // 메시지 전달 후 약간의 딜레이를 두고 창 닫기
        setTimeout(() => window.close(), 100);
      }
    } else {
      // opener가 없으면 (직접 접근) 에러 메시지 표시
      console.error("This page should be opened in a popup");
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

export default function NotionCallbackPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-slate-50">
          <div className="text-center">
            <div className="mx-auto h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" />
            <p className="mt-4 text-slate-600">로딩 중...</p>
          </div>
        </div>
      }
    >
      <NotionCallbackContent />
    </Suspense>
  );
}
