"use client";

import { useEffect, useState } from "react";
import { useAnalysisStore } from "@/stores/analysisStore";
import { useNotionStore } from "@/stores/notionStore";
import MessageContent from "@/components/chat/MessageContent";
import DatabaseSelectModal from "@/components/notion/DatabaseSelectModal";

export default function VideoInfo() {
  const {
    metadata,
    summary,
    keywords,
    summaryMarkdown,
    isAnalyzing,
    error,
    seekTime,
    clearSeekTime,
    seekTo,
  } = useAnalysisStore();

  const { isConnected } = useNotionStore();

  // iframe src 상태 (seekTime이 변경될 때 업데이트)
  const [iframeSrc, setIframeSrc] = useState("");
  const [isModalOpen, setIsModalOpen] = useState(false);

  // metadata 또는 seekTime이 변경되면 iframe src 업데이트
  useEffect(() => {
    if (!metadata?.video_id) return;

    let newSrc;
    if (seekTime !== null) {
      newSrc = `https://www.youtube.com/embed/${metadata.video_id}?start=${Math.floor(seekTime)}&autoplay=1&enablejsapi=1`;
    } else {
      newSrc = `https://www.youtube.com/embed/${metadata.video_id}?enablejsapi=1`;
    }

    // 비동기로 상태 업데이트하여 cascading render 방지
    const timeoutId = setTimeout(() => {
      setIframeSrc(newSrc);
      if (seekTime !== null) {
        clearSeekTime();
      }
    }, 0);

    return () => clearTimeout(timeoutId);
  }, [metadata?.video_id, seekTime, clearSeekTime]);

  // 타임스탬프 문자열을 초로 변환 (MM:SS 또는 HH:MM:SS)
  const parseTimestamp = (timestamp) => {
    const parts = timestamp.split(":").map(Number);
    if (parts.length === 2) {
      return parts[0] * 60 + parts[1];
    } else if (parts.length === 3) {
      return parts[0] * 3600 + parts[1] * 60 + parts[2];
    }
    return 0;
  };

  // 타임스탬프 클릭 핸들러
  const handleTimestampClick = (timestamp) => {
    const seconds = parseTimestamp(timestamp);
    seekTo(seconds);
  };

  // 영상 요약 저장 모달 열기
  const handleOpenSaveModal = () => {
    if (!summaryMarkdown || !metadata) return;
    setIsModalOpen(true);
  };

  // 저장 성공 핸들러 - 저장된 페이지를 새 창으로 열기
  const handleSaveSuccess = (result) => {
    if (result.pageUrl) {
      window.open(result.pageUrl, "_blank");
    }
  };

  if (isAnalyzing) {
    return (
      <div className="rounded-lg border border-slate-200 bg-white p-6">
        <div className="flex flex-col gap-3">
          <div className="flex items-center gap-3">
            <div className="h-5 w-5 animate-spin rounded-full border-2 border-blue-600 border-t-transparent" />
            <span className="text-slate-600">영상을 분석하고 있습니다...</span>
          </div>
          <p className="text-sm text-slate-500">
            자막 추출 및 AI 분석에 2~4분이 소요됩니다. 잠시만 기다려주세요.
          </p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-6">
        <p className="text-red-600">{error}</p>
      </div>
    );
  }

  if (!metadata) {
    return (
      <div className="rounded-lg border border-slate-200 bg-slate-50 p-6 text-center text-slate-500">
        YouTube URL을 입력하고 분석 버튼을 클릭하세요.
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* 메타데이터 + 영상 플레이어 */}
      <div className="rounded-lg border border-slate-200 bg-white p-4">
        <div className="space-y-3">
          <h3 className="font-medium text-slate-900 flex-3">
            {metadata.title}
          </h3>
          {/* 영상 플레이어 */}
          {iframeSrc && (
            <iframe
              src={iframeSrc}
              title={metadata.title}
              className="w-full aspect-video rounded"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen
            />
          )}
          {/* 영상 정보 */}
          <div className="flex gap-1 justify-between items-center">
            <p className="mt-1 text-sm text-slate-600">{metadata.channel}</p>
            {summaryMarkdown && (
              <button
                type="button"
                onClick={handleOpenSaveModal}
                disabled={!isConnected}
                className="rounded-md bg-slate-900 px-3 py-1.5 text-sm text-white hover:bg-slate-800 disabled:bg-slate-300 disabled:cursor-not-allowed"
              >
                영상 요약 저장
              </button>
            )}
          </div>
        </div>
      </div>

      {/* 키워드 */}
      {keywords?.length > 0 && (
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <div className="flex flex-wrap gap-2">
            {keywords.map((keyword, idx) => (
              <span
                key={idx}
                className="rounded-full bg-blue-100 px-3 py-1 text-sm text-blue-700"
              >
                {keyword}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* 요약 - 마크다운 형식 우선 */}
      {summaryMarkdown ? (
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <MessageContent content={summaryMarkdown} role="assistant" />
        </div>
      ) : (
        summary && (
          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <p className="text-sm text-slate-900">{summary.one_line_summary}</p>

            {summary.sections?.length > 0 && (
              <div className="mt-4 space-y-2">
                {summary.sections.map((section, idx) => (
                  <details key={idx} className="group">
                    <summary className="cursor-pointer rounded-lg bg-slate-50 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100">
                      <button
                        type="button"
                        onClick={(e) => {
                          e.preventDefault();
                          handleTimestampClick(section.timestamp);
                        }}
                        className="text-blue-600 hover:text-blue-800 hover:underline"
                      >
                        [{section.timestamp}]
                      </button>{" "}
                      {section.title}
                    </summary>
                    <ul className="mt-2 space-y-1 pl-4">
                      {section.points?.map((point, pIdx) => (
                        <li key={pIdx} className="text-sm text-slate-900">
                          • {point}
                        </li>
                      ))}
                    </ul>
                  </details>
                ))}
              </div>
            )}
          </div>
        )
      )}

      {/* 데이터베이스 선택 모달 */}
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
