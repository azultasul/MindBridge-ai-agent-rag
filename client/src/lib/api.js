const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export async function fetchSample(query) {
  const url = new URL("/sample/query", API_BASE);

  const res = await fetch(url.toString(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query }),
  });

  const data = await res.json();

  if (!res.ok) {
    const message = data?.message || `Request failed: ${res.status}`;
    throw new Error(message);
  }

  return data;
}

/**
 * YouTube 영상 분석 API 호출
 */
export async function analyzeVideo(videoUrl) {
  const url = new URL("/api/v1/video/analyze", API_BASE);

  const res = await fetch(url.toString(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url: videoUrl }),
  });

  const data = await res.json();

  if (!res.ok) {
    const message = data?.detail || data?.error || `Request failed: ${res.status}`;
    throw new Error(message);
  }

  if (!data.success) {
    throw new Error(data.error || "분석에 실패했습니다.");
  }

  return data;
}

/**
 * 챗봇 API 호출 (비스트리밍)
 */
export async function sendChatMessage(message, videoContext, chatHistory) {
  const url = new URL("/api/v1/chat", API_BASE);

  const res = await fetch(url.toString(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      video_context: videoContext,
      chat_history: chatHistory,
      stream: false,
    }),
  });

  const data = await res.json();

  if (!res.ok) {
    const errorMessage = data?.detail || data?.error || `Request failed: ${res.status}`;
    throw new Error(errorMessage);
  }

  if (!data.success) {
    throw new Error(data.error || "응답 생성에 실패했습니다.");
  }

  return data.message;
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
