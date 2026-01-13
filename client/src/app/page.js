"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useNotionStore } from "@/stores/notionStore";
import { useAnalysisStore } from "@/stores/analysisStore";
import { useHydration } from "@/hooks/useHydration";

export default function Home() {
  const router = useRouter();
  const isHydrated = useHydration(useNotionStore);
  const isConnected = useNotionStore((state) => state.isConnected);
  const metadata = useAnalysisStore((state) => state.metadata);

  useEffect(() => {
    if (!isHydrated) return;

    if (!isConnected) {
      router.replace("/connect");
    } else if (metadata) {
      router.replace("/video");
    } else {
      router.replace("/analyze");
    }
  }, [isHydrated, isConnected, metadata, router]);

  return (
    <main className="flex min-h-screen items-center justify-center bg-black">
      <div className="h-10 w-10 animate-spin rounded-full border-4 border-white/20 border-t-violet-500" />
    </main>
  );
}
