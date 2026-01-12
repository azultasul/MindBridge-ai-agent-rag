import { create } from "zustand";

export const useAnalysisStore = create((set, get) => ({
  // 영상 분석 상태
  isAnalyzing: false,
  videoUrl: "",

  // 분석 결과
  metadata: null,
  summary: null,
  keywords: [],
  transcriptChunks: [],
  summaryMarkdown: null,

  // 에러
  error: null,

  // 영상 탐색 (타임스탬프 클릭 시 사용)
  seekTime: null, // 초 단위

  // Actions
  setVideoUrl: (url) => set({ videoUrl: url }),

  startAnalysis: () => set({ isAnalyzing: true, error: null }),

  // 영상 특정 시간으로 이동
  seekTo: (seconds) => set({ seekTime: seconds }),
  clearSeekTime: () => set({ seekTime: null }),

  setAnalysisResult: (result) =>
    set({
      isAnalyzing: false,
      metadata: result.metadata,
      summary: result.summary,
      keywords: result.keywords,
      transcriptChunks: result.transcript_chunks,
      summaryMarkdown: result.summary_markdown,
      error: null,
    }),

  setError: (error) => set({ isAnalyzing: false, error }),

  reset: () =>
    set({
      isAnalyzing: false,
      videoUrl: "",
      metadata: null,
      summary: null,
      keywords: [],
      transcriptChunks: [],
      summaryMarkdown: null,
      error: null,
    }),

  // 컨텍스트 생성 (챗봇용)
  getVideoContext: () => {
    const state = useAnalysisStore.getState();
    if (!state.metadata) return null;

    // Notion store에서 선택된 페이지 가져오기
    const { useNotionStore } = require("./notionStore");
    const notionContext = useNotionStore.getState().getNotionContext();

    // 자막 텍스트 생성 (타임스탬프 링크 포함)
    const videoId = state.metadata.video_id;
    const transcript = state.transcriptChunks
      ?.map((chunk) => {
        const mins = Math.floor(chunk.start / 60);
        const secs = Math.floor(chunk.start % 60);
        const timestamp = `${mins.toString().padStart(2, "0")}:${secs.toString().padStart(2, "0")}`;
        const totalSeconds = Math.floor(chunk.start);
        const youtubeLink = `https://youtu.be/${videoId}?t=${totalSeconds}`;
        return `[${timestamp}](${youtubeLink}) ${chunk.text}`;
      })
      .join("\n") || "";

    // 요약 텍스트 생성
    const summaryText = state.summary?.one_line_summary || "";

    return {
      video_id: state.metadata.video_id,
      video_title: state.metadata.title,
      video_channel: state.metadata.channel,
      video_summary: summaryText,
      transcript: transcript,
      related_docs: notionContext, // Notion 페이지 추가
    };
  },
}));
