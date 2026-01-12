"use client";

import { useCallback } from "react";
import { useNotionStore } from "@/stores/notionStore";
import { getNotionAuthUrl, exchangeNotionCode } from "@/lib/notionApi";

export function useNotionAuth() {
  const { setConnection, disconnect, setError } = useNotionStore();
  const isConnected = useNotionStore((state) => state.isConnected);
  const workspaceInfo = useNotionStore((state) => state.workspaceInfo);

  /**
   * Notion OAuth 연결 시작 (팝업 방식)
   */
  const connect = useCallback(async () => {
    try {
      setError(null);

      // 1. 백엔드에서 OAuth URL 가져오기
      const authUrl = await getNotionAuthUrl();

      // 2. 팝업 윈도우 열기
      const width = 600;
      const height = 700;
      const left = window.screenX + (window.outerWidth - width) / 2;
      const top = window.screenY + (window.outerHeight - height) / 2;

      const popup = window.open(
        authUrl,
        "Notion OAuth",
        `width=${width},height=${height},left=${left},top=${top}`
      );

      if (!popup) {
        throw new Error(
          "팝업이 차단되었습니다. 브라우저의 팝업 차단을 해제해주세요."
        );
      }

      // 3. postMessage 이벤트 리스너로 OAuth 결과 대기
      return new Promise((resolve, reject) => {
        const handleMessage = async (event) => {
          // 보안: origin 확인
          if (event.origin !== window.location.origin) return;

          if (event.data.type === "NOTION_OAUTH_SUCCESS") {
            const { code } = event.data;

            try {
              // 4. authorization code를 access token으로 교환
              const { accessToken, workspaceInfo } =
                await exchangeNotionCode(code);

              // 5. Store에 저장
              setConnection(accessToken, workspaceInfo);

              window.removeEventListener("message", handleMessage);
              popup?.close();
              resolve({ accessToken, workspaceInfo });
            } catch (error) {
              setError(error.message);
              window.removeEventListener("message", handleMessage);
              popup?.close();
              reject(error);
            }
          } else if (event.data.type === "NOTION_OAUTH_ERROR") {
            const error = new Error(event.data.error || "OAuth failed");
            setError(error.message);
            window.removeEventListener("message", handleMessage);
            popup?.close();
            reject(error);
          }
        };

        window.addEventListener("message", handleMessage);

        // 팝업이 닫혔는지 주기적으로 확인
        const checkClosed = setInterval(() => {
          if (popup?.closed) {
            clearInterval(checkClosed);
            window.removeEventListener("message", handleMessage);
            reject(new Error("OAuth가 취소되었습니다."));
          }
        }, 500);
      });
    } catch (error) {
      setError(error.message);
      throw error;
    }
  }, [setConnection, setError]);

  return {
    connect,
    disconnect,
    isConnected,
    workspaceInfo,
  };
}
