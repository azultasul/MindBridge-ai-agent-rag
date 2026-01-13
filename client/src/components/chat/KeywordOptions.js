"use client";

export default function KeywordOptions({
  keyword,
  workspaceName,
  onSelectVideo,
  onSelectNotion,
  disabled,
}) {
  return (
    <div className="flex flex-col gap-2">
      {/* 영상 기반 옵션 */}
      <button
        onClick={onSelectVideo}
        disabled={disabled}
        className="group flex items-start gap-3 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-left text-slate-300 transition-all hover:border-violet-500/50 hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-50"
      >
        <div className="flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full bg-violet-500/20 text-xs font-bold text-violet-400">
          1
        </div>
        <span>
          영상에서 언급된 <strong className="text-white">'{keyword}'</strong>{" "}
          관련 내용을 설명해 드릴까요?
        </span>
      </button>

      {/* 노션 기반 옵션 */}
      <button
        onClick={onSelectNotion}
        disabled={disabled}
        className="group flex items-start gap-3 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-left text-slate-300 transition-all hover:border-blue-500/50 hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-50"
      >
        <div className="flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full bg-blue-500/20 text-xs font-bold text-blue-400">
          2
        </div>
        <span>
          {workspaceName ? (
            <>
              <strong className="text-white">{workspaceName}</strong>님의
              Notion에서 <strong className="text-white">'{keyword}'</strong>에
              대해 찾아볼까요?
            </>
          ) : (
            <>
              Notion에서 <strong className="text-white">'{keyword}'</strong>에
              대해 찾아볼까요?
            </>
          )}
        </span>
      </button>
    </div>
  );
}
