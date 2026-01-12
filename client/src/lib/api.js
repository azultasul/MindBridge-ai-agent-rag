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

// =============================================================================
// Notion API
// =============================================================================

/**
 * Notion OAuth 인증 URL 가져오기
 */
export async function getNotionAuthUrl() {
  const url = new URL("/api/v1/notion/auth", API_BASE);

  const res = await fetch(url.toString());
  const data = await res.json();

  if (!res.ok) {
    throw new Error(data?.detail || "Failed to get auth URL");
  }

  return data.auth_url;
}

/**
 * Notion 데이터베이스 목록 조회
 */
export async function fetchNotionDatabases(accessToken) {
  const url = new URL("/api/v1/notion/databases", API_BASE);

  const res = await fetch(url.toString(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ access_token: accessToken }),
  });

  const data = await res.json();

  if (!res.ok || !data.success) {
    throw new Error(data?.error || "Failed to fetch databases");
  }

  return data.databases;
}

/**
 * Notion 데이터베이스 스키마 조회
 * @param {string} accessToken
 * @param {string} databaseId
 * @returns {Promise<Array<{id: string, name: string, type: string, options?: Array}>>}
 */
export async function fetchNotionDatabaseSchema(accessToken, databaseId) {
  const url = new URL("/api/v1/notion/databases/schema", API_BASE);

  const res = await fetch(url.toString(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      access_token: accessToken,
      database_id: databaseId,
    }),
  });

  const data = await res.json();

  if (!res.ok || !data.success) {
    throw new Error(data?.error || "Failed to fetch database schema");
  }

  return data.properties;
}

/**
 * Notion 페이지 생성
 * @param {string} accessToken
 * @param {string} databaseId
 * @param {string} title
 * @param {string} markdownContent
 * @param {Object} properties - 사용자 지정 속성 {속성이름: {type, value}}
 */
export async function createNotionPage(accessToken, databaseId, title, markdownContent, properties = null) {
  const url = new URL("/api/v1/notion/pages", API_BASE);

  const body = {
    access_token: accessToken,
    database_id: databaseId,
    title,
    markdown_content: markdownContent,
  };

  if (properties) {
    body.properties = properties;
  }

  const res = await fetch(url.toString(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  const data = await res.json();

  if (!res.ok || !data.success) {
    throw new Error(data?.error || "Failed to create page");
  }

  return {
    pageId: data.page_id,
    pageUrl: data.page_url,
  };
}
