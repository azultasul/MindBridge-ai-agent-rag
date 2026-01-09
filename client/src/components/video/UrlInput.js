"use client";

import { useState } from "react";
import { useAnalysisStore } from "@/stores/analysisStore";
import { useVideoAnalysis } from "@/hooks/useVideoAnalysis";

const YOUTUBE_REGEX = /^(https?:\/\/)?(www\.)?(youtube\.com\/watch\?v=|youtu\.be\/)[\w-]+/;

export default function UrlInput() {
  const [url, setUrl] = useState("");
  const [validationError, setValidationError] = useState("");

  const { analyze, isLoading } = useVideoAnalysis();
  const { isAnalyzing } = useAnalysisStore();

  const handleSubmit = (e) => {
    e.preventDefault();

    if (!url.trim()) {
      setValidationError("URL을 입력해주세요.");
      return;
    }

    if (!YOUTUBE_REGEX.test(url)) {
      setValidationError("유효한 YouTube URL을 입력해주세요.");
      return;
    }

    setValidationError("");
    analyze(url);
  };

  const loading = isLoading || isAnalyzing;

  return (
    <form onSubmit={handleSubmit} className="w-full">
      <div className="flex gap-2">
        <input
          type="text"
          value={url}
          onChange={(e) => {
            setUrl(e.target.value);
            setValidationError("");
          }}
          placeholder="YouTube URL을 입력하세요 (예: https://youtube.com/watch?v=...)"
          className="flex-1 rounded-lg border border-slate-300 bg-white px-4 py-3 text-sm text-slate-900 outline-none placeholder:text-slate-400 focus:border-blue-500 focus:ring-1 focus:ring-blue-500 disabled:bg-slate-100"
          disabled={loading}
        />
        <button
          type="submit"
          disabled={loading}
          className="rounded-lg bg-blue-600 px-6 py-3 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
        >
          {loading ? "분석 중..." : "분석"}
        </button>
      </div>
      {validationError && (
        <p className="mt-2 text-sm text-red-500">{validationError}</p>
      )}
    </form>
  );
}
