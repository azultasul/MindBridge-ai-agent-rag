"use client";

import { useCallback } from "react";
import { useNotionStore } from "@/stores/notionStore";
import { getNotionAuthUrl } from "@/lib/notionApi";

export function useNotionAuth() {
  // 개별 selector 사용 (객체 반환 대신)
  const setConnection = useNotionStore((state) => state.setConnection);
  const disconnect = useNotionStore((state) => state.disconnect);
  const setError = useNotionStore((state) => state.setError);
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
            // 서버가 이미 token 교환을 완료했으므로 바로 저장
            const { accessToken, workspaceInfo } = event.data;

            try {
              // Store에 저장
              setConnection(accessToken, workspaceInfo);

              window.removeEventListener("message", handleMessage);
              resolve({ accessToken, workspaceInfo });
            } catch (error) {
              setError(error.message);
              window.removeEventListener("message", handleMessage);
              reject(error);
            }
          } else if (event.data.type === "NOTION_OAUTH_ERROR") {
            const error = new Error(event.data.error || "OAuth failed");
            setError(error.message);
            window.removeEventListener("message", handleMessage);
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
