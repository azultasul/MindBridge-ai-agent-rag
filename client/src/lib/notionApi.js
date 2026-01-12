const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

/**
 * Notion OAuth 인증 URL 가져오기
 */
export async function getNotionAuthUrl() {
  const url = new URL("/api/v1/notion/auth", API_BASE);

  const res = await fetch(url.toString(), {
    method: "GET",
  });

  const data = await res.json();

  if (!res.ok) {
    throw new Error(data?.detail || "Failed to get auth URL");
  }

  return data.auth_url;
}

/**
 * OAuth authorization code를 access token으로 교환
 */
export async function exchangeNotionCode(code) {
  const url = new URL("/api/v1/notion/callback", API_BASE);
  url.searchParams.append("code", code);

  const res = await fetch(url.toString(), {
    method: "GET",
  });

  const data = await res.json();

  if (!res.ok) {
    throw new Error(data?.detail || "Failed to exchange code");
  }

  return {
    accessToken: data.access_token,
    workspaceInfo: {
      name: data.workspace_name,
      id: data.workspace_id,
      botId: data.bot_id,
    },
  };
}

/**
 * Notion 페이지 검색 (메타데이터만 - 빠름)
 */
export async function searchNotionPagesMetadata(
  accessToken,
  query = "",
  pageSize = 50
) {
  const url = new URL("/api/v1/notion/search/metadata", API_BASE);

  const res = await fetch(url.toString(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      access_token: accessToken,
      query: query,
      page_size: pageSize,
    }),
  });

  const data = await res.json();

  if (!res.ok) {
    throw new Error(data?.detail || "Failed to search pages");
  }

  if (!data.success) {
    throw new Error(data.error || "Search failed");
  }

  return data;
}

/**
 * Notion 페이지 검색 (본문 포함 - 느림)
 */
export async function searchNotionPages(
  accessToken,
  query = "",
  pageSize = 50
) {
  const url = new URL("/api/v1/notion/search", API_BASE);

  const res = await fetch(url.toString(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      access_token: accessToken,
      query: query,
      page_size: pageSize,
    }),
  });

  const data = await res.json();

  if (!res.ok) {
    throw new Error(data?.detail || "Failed to search pages");
  }

  if (!data.success) {
    throw new Error(data.error || "Search failed");
  }

  return data;
}

/**
 * Notion 페이지 본문에서 키워드 검색
 */
export async function searchNotionContent(
  accessToken,
  keyword,
  pageSize = 100
) {
  const url = new URL("/api/v1/notion/search/content", API_BASE);

  const res = await fetch(url.toString(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      access_token: accessToken,
      keyword: keyword,
      page_size: pageSize,
    }),
  });

  const data = await res.json();

  if (!res.ok) {
    throw new Error(data?.detail || "Failed to search content");
  }

  if (!data.success) {
    throw new Error(data.error || "Content search failed");
  }

  return data;
}

/**
 * 특정 페이지들의 본문 내용 가져오기
 */
export async function fetchPagesContent(accessToken, pageIds) {
  const url = new URL("/api/v1/notion/pages/content", API_BASE);

  const res = await fetch(url.toString(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      access_token: accessToken,
      page_ids: pageIds,
    }),
  });

  const data = await res.json();

  if (!res.ok) {
    throw new Error(data?.detail || "Failed to fetch pages content");
  }

  if (!data.success) {
    throw new Error(data.error || "Failed to fetch content");
  }

  return data;
}

/**
 * 노션 페이지들을 백그라운드에서 벡터 DB에 동기화
 */
export async function syncNotionPages(accessToken, pageIds) {
  const url = new URL("/api/v1/notion/sync-pages", API_BASE);

  const res = await fetch(url.toString(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      access_token: accessToken,
      page_ids: pageIds,
    }),
  });

  const data = await res.json();

  if (!res.ok) {
    throw new Error(data?.detail || "Failed to start sync");
  }

  if (!data.success) {
    throw new Error(data.error || "Failed to start sync");
  }

  return { taskId: data.task_id };
}

/**
 * 모든 노션 페이지를 백그라운드에서 벡터 DB에 동기화
 * 온보딩에서 "전체 페이지 불러오기" 선택 시 사용
 */
export async function syncAllNotionPages(accessToken) {
  const url = new URL("/api/v1/notion/sync-all-pages", API_BASE);

  const res = await fetch(url.toString(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      access_token: accessToken,
    }),
  });

  const data = await res.json();

  if (!res.ok) {
    throw new Error(data?.detail || "Failed to start sync");
  }

  if (!data.success) {
    throw new Error(data.error || "Failed to start sync");
  }

  return { taskId: data.task_id };
}

/**
 * 동기화 작업 진행 상태 조회
 */
export async function getSyncStatus(taskId) {
  const url = new URL(`/api/v1/notion/sync-status/${taskId}`, API_BASE);

  const res = await fetch(url.toString(), {
    method: "GET",
  });

  const data = await res.json();

  if (!res.ok) {
    throw new Error(data?.detail || "Failed to get sync status");
  }

  if (!data.success) {
    throw new Error(data.error || "Failed to get sync status");
  }

  return {
    status: data.status,
    progress: data.progress,
    total: data.total,
    error: data.error,
  };
}
