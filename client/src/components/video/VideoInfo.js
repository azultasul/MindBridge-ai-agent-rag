"use client";

import { useEffect, useState, useRef } from "react";
import { useAnalysisStore } from "@/stores/analysisStore";
import { useNotionStore } from "@/stores/notionStore";
import MessageContent from "@/components/chat/MessageContent";
import DatabaseSelectModal from "@/components/notion/DatabaseSelectModal";

export default function VideoInfo() {
  const metadata = useAnalysisStore((state) => state.metadata);
  const summary = useAnalysisStore((state) => state.summary);
  const summaryMarkdown = useAnalysisStore((state) => state.summaryMarkdown);
  const isAnalyzing = useAnalysisStore((state) => state.isAnalyzing);
  const error = useAnalysisStore((state) => state.error);
  const seekTime = useAnalysisStore((state) => state.seekTime);
  const clearSeekTime = useAnalysisStore((state) => state.clearSeekTime);
  const seekTo = useAnalysisStore((state) => state.seekTo);

  const isConnected = useNotionStore((state) => state.isConnected);

  const [iframeSrc, setIframeSrc] = useState("");
  const [iframeKey, setIframeKey] = useState(0);
  const [isModalOpen, setIsModalOpen] = useState(false);

  useEffect(() => {
    if (metadata?.video_id) {
      console.log("video_id:", metadata.video_id);
    }
  }, [metadata?.video_id]);

  // 초기 iframe src 설정
  useEffect(() => {
    if (!metadata?.video_id) return;
    const timer = setTimeout(() => {
      setIframeSrc(`https://www.youtube.com/embed/${metadata.video_id}?enablejsapi=1`);
    }, 0);
    return () => clearTimeout(timer);
  }, [metadata?.video_id]);

  // 타임스탬프 클릭 시 영상 이동
  useEffect(() => {
    if (!metadata?.video_id || seekTime === null) return;

    const newSrc = `https://www.youtube.com/embed/${metadata.video_id}?start=${Math.floor(
      seekTime
    )}&autoplay=1&enablejsapi=1`;

    const timer = setTimeout(() => {
      console.log("[VideoInfo] seek", { seekTime, newSrc });
      setIframeSrc(newSrc);
      setIframeKey((prev) => prev + 1);
      clearSeekTime();
    }, 0);

    return () => clearTimeout(timer);
  }, [metadata?.video_id, seekTime, clearSeekTime]);

  const parseTimestamp = (timestamp) => {
    const parts = timestamp.split(":").map(Number);
    if (parts.length === 2) {
      return parts[0] * 60 + parts[1];
    } else if (parts.length === 3) {
      return parts[0] * 3600 + parts[1] * 60 + parts[2];
    }
    return 0;
  };

  const handleTimestampClick = (timestamp) => {
    const seconds = parseTimestamp(timestamp);
    seekTo(seconds);
  };

  const handleOpenSaveModal = () => {
    if (!summaryMarkdown || !metadata) return;
    setIsModalOpen(true);
  };

  const handleSaveSuccess = (result) => {
    if (result.pageUrl) {
      window.open(result.pageUrl, "_blank");
    }
  };

  if (isAnalyzing) {
    return (
      <div className="flex h-full items-center justify-center text-center text-slate-300">
        <div className="flex flex-col items-center gap-4">
          <div className="h-10 w-10 animate-spin rounded-full border-4 border-white/20 border-t-violet-500" />
          <span className="font-semibold">영상을 분석하고 있습니다...</span>
          <p className="text-sm text-slate-400">
            자막 추출 및 AI 분석에 2~4분이 소요됩니다.
          </p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex h-full items-center justify-center rounded-2xl border border-red-500/20 bg-red-500/10 p-6 text-center text-red-400">
        <p>{error}</p>
      </div>
    );
  }

  if (!metadata) {
    return (
      <div className="flex h-full items-center justify-center text-center text-slate-400">
        <div className="space-y-2">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-gradient-to-br from-blue-500/20 to-violet-500/20">
            <svg
              className="h-6 w-6 text-violet-400"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"
              />
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
          </div>
          <p>YouTube URL을 입력하고 분석 버튼을 클릭하세요.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col gap-4">
      {/* 영상 제목 및 플레이어 */}
      <div className="flex-shrink-0 space-y-3">
        <h3 className="truncate text-lg font-bold text-white" title={metadata.title}>{metadata.title}</h3>
        {iframeSrc && (
          <div className="aspect-video w-full overflow-hidden rounded-xl">
            <iframe
              key={iframeKey}
              src={iframeSrc}
              title={metadata.title}
              className="h-full w-full"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen
            />
          </div>
        )}
        <div className="flex items-center justify-between gap-4">
          <p className="text-sm text-slate-400">{metadata.channel}</p>
          {summaryMarkdown && (
            <button
              type="button"
              onClick={handleOpenSaveModal}
              disabled={!isConnected}
              className="rounded-lg border border-white/20 bg-white/5 px-3 py-1.5 text-sm text-slate-300 transition-colors hover:bg-white/10 hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
            >
              영상 요약 저장
            </button>
          )}
        </div>
      </div>

      {/* 요약 영역 */}
      <div className="min-h-0 flex-1 overflow-y-auto pr-2">
        {summaryMarkdown ? (
          <MessageContent content={summaryMarkdown} role="assistant" />
        ) : (
          summary && (
            <div className="space-y-3">
              <p className="text-slate-300">{summary.one_line_summary}</p>
              {summary.sections?.length > 0 &&
                summary.sections.map((section, idx) => (
                  <details key={idx} className="group">
                    <summary className="cursor-pointer list-none rounded-lg border border-white/10 bg-white/5 p-3 font-medium text-white hover:bg-white/10">
                      <button
                        type="button"
                        onClick={(e) => {
                          e.preventDefault();
                          handleTimestampClick(section.timestamp);
                        }}
                        className="font-semibold text-violet-400 hover:underline"
                      >
                        [{section.timestamp}]
                      </button>{" "}
                      {section.title}
                    </summary>
                    <ul className="mt-2 space-y-1.5 pl-6 text-slate-400">
                      {section.points?.map((point, pIdx) => (
                        <li
                          key={pIdx}
                          className="before:mr-2 before:content-['•']"
                        >
                          {point}
                        </li>
                      ))}
                    </ul>
                  </details>
                ))}
            </div>
          )
        )}
      </div>

      <DatabaseSelectModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title={metadata?.title || "영상 요약"}
        markdownContent={summaryMarkdown}
        onSuccess={handleSaveSuccess}
      />
    </div>
  );
}
