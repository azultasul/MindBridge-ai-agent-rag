"use client";

import { useEffect, useState } from "react";

/**
 * Zustand persist store의 hydration 상태를 관리하는 훅
 * SSR과 클라이언트 간의 hydration mismatch를 방지합니다.
 */
export function useHydration(store) {
  const [isHydrated, setIsHydrated] = useState(false);

  useEffect(() => {
    // persist store인 경우에만 rehydrate 호출
    if (store.persist?.rehydrate) {
      store.persist.rehydrate();
    }
    setIsHydrated(true);
  }, [store]);

  return isHydrated;
}
