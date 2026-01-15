const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

/**
 * YouTube 영상 분석 API 호출
 * 영상 분석에는 2-4분이 소요될 수 있습니다 (자막 추출 + LLM 분석)
 */
export async function analyzeVideo(videoUrl) {
  const url = new URL("/api/v1/video/analyze", API_BASE);

  // 5분 타임아웃 (영상 분석에 2-4분 소요)
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 5 * 60 * 1000);

  try {
    const res = await fetch(url.toString(), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: videoUrl }),
      signal: controller.signal,
    });

    clearTimeout(timeoutId);

    const data = await res.json();

    if (!res.ok) {
      const message = data?.detail || data?.error || `Request failed: ${res.status}`;
      throw new Error(message);
    }

    if (!data.success) {
      throw new Error(data.error || "분석에 실패했습니다.");
    }

    return data;
  } catch (error) {
    clearTimeout(timeoutId);
    if (error.name === "AbortError") {
      throw new Error("분석 시간이 초과되었습니다. 다시 시도해주세요.");
    }
    throw error;
  }
}

/**
 * 챗봇 스트리밍 API 호출
 */
export async function streamChatMessage(message, videoContext, chatHistory, onChunk) {
  const url = new URL("/api/v1/chat", API_BASE);

  const res = await fetch(url.toString(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      video_context: videoContext,
      chat_history: chatHistory,
      stream: true,
    }),
  });

  if (!res.ok) {
    throw new Error(`Request failed: ${res.status}`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();

  let fullContent = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    const chunk = decoder.decode(value);
    const lines = chunk.split("\n");

    for (const line of lines) {
      if (line.startsWith("data: ")) {
        const data = line.slice(6);

        if (data === "[DONE]") {
          return fullContent;
        }

        try {
          const parsed = JSON.parse(data);
          if (parsed.content) {
            fullContent += parsed.content;
            onChunk(parsed.content);
          }
          if (parsed.error) {
            throw new Error(parsed.error);
          }
        } catch (e) {
          // JSON 파싱 실패 시 무시
        }
      }
    }
  }

  return fullContent;
}

/**
 * 대화 요약 API 호출
 * @param {Array} messages - 대화 메시지 배열 [{role: "user"|"assistant", content: "..."}]
 * @returns {Promise<{markdown: string, topics: string[], overall_summary: string}>}
 */
export async function summarizeDialogue(messages) {
  const url = new URL("/api/v1/dialogue-summary/summarize", API_BASE);

  const res = await fetch(url.toString(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages }),
  });

  const data = await res.json();

  if (!res.ok) {
    const errorMessage = data?.detail || data?.error || `Request failed: ${res.status}`;
    throw new Error(errorMessage);
  }

  return data;
}
