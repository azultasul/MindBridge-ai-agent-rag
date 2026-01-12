"use client";

import { useAnalysisStore } from "@/stores/analysisStore";

export default function VideoInfo() {
  const { metadata, summary, keywords, isAnalyzing, error } = useAnalysisStore();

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

  // 영상 길이 포맷팅
  const formatDuration = (seconds) => {
    const hrs = Math.floor(seconds / 3600);
    const mins = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;

    if (hrs > 0) {
      return `${hrs}:${mins.toString().padStart(2, "0")}:${secs.toString().padStart(2, "0")}`;
    }
    return `${mins}:${secs.toString().padStart(2, "0")}`;
  };

  return (
    <div className="space-y-4">
      {/* 메타데이터 */}
      <div className="rounded-lg border border-slate-200 bg-white p-4">
        <div className="flex gap-4">
          <a
            href={`https://youtu.be/${metadata.video_id}`}
            target="_blank"
            rel="noopener noreferrer"
            className="group relative block flex-shrink-0"
          >
            <img
              src={metadata.thumbnail_url}
              alt={metadata.title}
              className="h-24 w-40 rounded object-cover transition-opacity group-hover:opacity-75"
            />
            <div className="absolute inset-0 flex items-center justify-center opacity-0 transition-opacity group-hover:opacity-100">
              <div className="rounded-full bg-red-600 p-2">
                <svg
                  className="h-6 w-6 text-white"
                  fill="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path d="M8 5v14l11-7z" />
                </svg>
              </div>
            </div>
          </a>
          <div className="flex-1">
            <h3 className="font-medium text-slate-900">{metadata.title}</h3>
            <p className="mt-1 text-sm text-slate-600">{metadata.channel}</p>
            <p className="mt-1 text-sm text-slate-500">
              {formatDuration(metadata.duration)}
            </p>
          </div>
        </div>
      </div>

      {/* 키워드 */}
      {keywords?.length > 0 && (
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <h4 className="mb-2 text-sm font-medium text-slate-700">핵심 키워드</h4>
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

      {/* 요약 */}
      {summary && (
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <h4 className="mb-2 text-sm font-medium text-slate-700">영상 요약</h4>
          <p className="text-sm text-slate-600">{summary.one_line_summary}</p>

          {summary.sections?.length > 0 && (
            <div className="mt-4 space-y-2">
              {summary.sections.map((section, idx) => (
                <details key={idx} className="group">
                  <summary className="cursor-pointer rounded-lg bg-slate-50 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100">
                    [{section.timestamp}] {section.title}
                  </summary>
                  <ul className="mt-2 space-y-1 pl-4">
                    {section.points?.map((point, pIdx) => (
                      <li key={pIdx} className="text-sm text-slate-600">
                        • {point}
                      </li>
                    ))}
                  </ul>
                </details>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
