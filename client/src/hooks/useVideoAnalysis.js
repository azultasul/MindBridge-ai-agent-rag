"use client";

import { useMutation } from "@tanstack/react-query";
import { analyzeVideo } from "@/lib/api";
import { useAnalysisStore } from "@/stores/analysisStore";

export function useVideoAnalysis() {
  const { startAnalysis, setAnalysisResult, setError } = useAnalysisStore();

  const mutation = useMutation({
    mutationFn: (videoUrl) => analyzeVideo(videoUrl),
    onMutate: () => {
      startAnalysis();
    },
    onSuccess: (data) => {
      setAnalysisResult(data);
    },
    onError: (error) => {
      setError(error.message);
    },
  });

  return {
    analyze: mutation.mutate,
    isLoading: mutation.isPending,
    error: mutation.error,
  };
}
