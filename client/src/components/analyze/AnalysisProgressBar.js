"use client";

import { useState, useEffect } from "react";

export default function AnalysisProgressBar({
  analysisStep,
  setAnalysisStep,
  isComplete,
}) {
  const [progress, setProgress] = useState(0);

  // 각 단계별 목표 progress와 소요 시간 (초 단위)
  const stepConfig = [
    { target: 5, duration: 1 }, // validate_url: 1초
    { target: 15, duration: 3 }, // fetch_metadata: 3초
    { target: 55, duration: 50 }, // fetch_transcript: 50초 (가장 오래 걸림)
    { target: 75, duration: 15 }, // analyze_content: 15초
    { target: 95, duration: 10 }, // store_vectors: 10초
  ];

  // 완료 시 100%로 설정 (별도 effect로 분리)
  useEffect(() => {
    if (isComplete) {
      const timer = setTimeout(() => setProgress(100), 0);
      return () => clearTimeout(timer);
    }
  }, [isComplete]);

  // 단계별 진행률 애니메이션
  useEffect(() => {
    if (isComplete || analysisStep < 1 || analysisStep > 5) return;

    const config = stepConfig[analysisStep - 1];
    const prevTarget =
      analysisStep > 1 ? stepConfig[analysisStep - 2].target : 0;
    const targetProgress = config.target;
    const duration = config.duration * 1000; // ms
    const startTime = Date.now();

    const interval = setInterval(() => {
      const elapsed = Date.now() - startTime;
      const stepProgress = Math.min(elapsed / duration, 0.95); // 95%까지만 (다음 단계 대기)

      const currentProgress =
        prevTarget + (targetProgress - prevTarget) * stepProgress;
      setProgress(currentProgress);

      // 해당 단계 시간의 95% 경과 시 다음 단계로 (실제 서버 응답 전 시뮬레이션)
      if (elapsed >= duration * 0.95 && analysisStep < 5) {
        setTimeout(() => setAnalysisStep(analysisStep + 1), 0);
      }
    }, 100);

    return () => clearInterval(interval);
  }, [analysisStep, isComplete, setAnalysisStep]);

  return (
    <div className="mx-auto w-72 space-y-3">
      <div className="h-2 overflow-hidden rounded-full bg-white/10">
        <div
          className="h-full rounded-full bg-gradient-to-r from-blue-500 to-violet-500 transition-all duration-300 ease-out"
          style={{ width: `${progress}%` }}
        />
      </div>
      <div className="flex justify-between text-xs text-slate-500">
        <span>{Math.round(progress)}%</span>
        <span>{analysisStep}/5 단계</span>
      </div>
    </div>
  );
}
