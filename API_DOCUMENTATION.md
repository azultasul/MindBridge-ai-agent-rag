# MindBridge API Documentation

## Base URL

```
http://127.0.0.1:8000
```

## Swagger UI

```
http://127.0.0.1:8000/docs
```

---

## 📹 Video Analysis API

### POST `/api/v1/video/analyze`

YouTube 영상을 분석하여 자막, 요약, 키워드를 추출합니다.

#### Request

```http
POST /api/v1/video/analyze
Content-Type: application/json

{
  "url": "https://www.youtube.com/watch?v=VIDEO_ID"
}
```

#### Response

```json
{
  "success": true,
  "metadata": {
    "video_id": "VIDEO_ID",
    "title": "영상 제목",
    "channel": "채널명",
    "duration": 600,
    "thumbnail_url": "https://i.ytimg.com/...",
    "published_at": "2024-01-01T00:00:00Z"
  },
  "summary": {
    "one_line_summary": "영상의 핵심 내용 한 줄 요약",
    "sections": [
      {
        "title": "섹션 제목",
        "key_points": [
          "핵심 포인트 1",
          "핵심 포인트 2"
        ]
      }
    ]
  },
  "keywords": ["키워드1", "키워드2", "키워드3"],
  "transcript_chunks": [
    {
      "text": "자막 텍스트",
      "start": 0.0,
      "duration": 5.0
    }
  ],
  "error": null
}
```

#### Error Response

```json
{
  "success": false,
  "metadata": null,
  "summary": null,
  "keywords": [],
  "transcript_chunks": [],
  "error": "Error message"
}
```

---

## 📚 Notion API

### Authentication

#### GET `/api/v1/notion/auth`

Notion OAuth 인증 URL을 반환합니다.

**Response:**
```json
{
  "auth_url": "https://api.notion.com/v1/oauth/authorize?..."
}
```

#### GET `/api/v1/notion/callback`

OAuth 콜백 처리 엔드포인트입니다.

**Query Parameters:**
- `code`: Authorization code
- `error`: Error message (선택)

**Response:** 프론트엔드 콜백 페이지로 리다이렉트

---

### Page Search

#### POST `/api/v1/notion/search/metadata` ⚡ (경량)

페이지 메타데이터만 가져옵니다 (content 제외). **빠른 페이지 목록 조회에 사용하세요.**

**Request:**
```json
{
  "access_token": "notion_access_token",
  "query": "검색어",
  "page_size": 50
}
```

**Response:**
```json
{
  "success": true,
  "pages": [
    {
      "id": "page-id-123",
      "title": "페이지 제목",
      "url": "https://notion.so/page-id-123",
      "content": "",
      "content_length": 0,
      "content_blocks": []
    }
  ],
  "total_count": 10,
  "error": null
}
```

#### POST `/api/v1/notion/search` (전체)

페이지 메타데이터 + 본문 내용을 가져옵니다. **느릴 수 있습니다.**

**Request:**
```json
{
  "access_token": "notion_access_token",
  "query": "검색어",
  "page_size": 10
}
```

**Response:**
```json
{
  "success": true,
  "pages": [
    {
      "id": "page-id-123",
      "title": "페이지 제목",
      "url": "https://notion.so/page-id-123",
      "content": "전체 텍스트 내용...",
      "content_length": 1500,
      "content_blocks": [
        {
          "block_id": "block-abc",
          "section": "Introduction",
          "type": "paragraph",
          "text": "블록 텍스트",
          "depth": 0,
          "url": "https://notion.so/page-id-123#blockabc"
        }
      ]
    }
  ],
  "total_count": 5,
  "error": null
}
```

#### POST `/api/v1/notion/pages/content` 🎯 (선택적)

특정 페이지들의 본문 내용만 가져옵니다. **페이지 선택 완료 시 사용하세요.**

**Request:**
```json
{
  "access_token": "notion_access_token",
  "page_ids": ["page-id-1", "page-id-2"]
}
```

**Response:**
```json
{
  "success": true,
  "pages": [
    {
      "id": "page-id-1",
      "title": "페이지 제목",
      "url": "https://notion.so/page-id-1",
      "content": "전체 텍스트 내용...",
      "content_length": 1500,
      "content_blocks": [
        {
          "block_id": "block-abc",
          "section": "Introduction",
          "type": "paragraph",
          "text": "블록 텍스트",
          "depth": 0,
          "url": "https://notion.so/page-id-1#blockabc"
        }
      ]
    }
  ],
  "total_count": 2,
  "error": null
}
```

---

### Content Search

#### POST `/api/v1/notion/search/content`

페이지 본문에서 키워드를 검색합니다.

**Request:**
```json
{
  "access_token": "notion_access_token",
  "keyword": "React Hooks",
  "page_size": 100
}
```

**Response:**
```json
{
  "success": true,
  "results": [
    {
      "id": "page-id-123",
      "title": "React 학습 노트",
      "url": "https://notion.so/page-id-123",
      "snippet": "...React Hooks는 함수형 컴포넌트에서...",
      "content": "전체 내용...",
      "content_length": 2000,
      "content_blocks": [...]
    }
  ],
  "total_count": 3,
  "error": null
}
```

---

## 💬 Chat API

### POST `/api/v1/chat`

영상 및 Notion 문서를 참조하여 AI와 대화합니다.

#### Request (Non-Streaming)

```json
{
  "message": "useState 사용법은?",
  "video_context": {
    "video_title": "React Tutorial",
    "video_channel": "Tech Channel",
    "video_summary": "React 기초 강의",
    "transcript": "[00:00] useState는...",
    "related_docs": [
      {
        "id": "page-123",
        "title": "React 학습 노트",
        "url": "https://notion.so/page-123",
        "content": "전체 내용...",
        "content_blocks": [
          {
            "block_id": "block-abc",
            "section": "Hooks 개념",
            "type": "paragraph",
            "text": "useState는 상태 관리를 위한 Hook입니다.",
            "depth": 0,
            "url": "https://notion.so/page-123#blockabc"
          }
        ]
      }
    ]
  },
  "chat_history": [
    {
      "role": "user",
      "content": "이전 질문"
    },
    {
      "role": "assistant",
      "content": "이전 답변"
    }
  ],
  "stream": false
}
```

#### Response (Non-Streaming)

```json
{
  "success": true,
  "message": "useState는 React의 Hook으로...\n\n출처: [React 학습 노트 > Hooks 개념](https://notion.so/page-123#blockabc)",
  "error": null
}
```

#### Request (Streaming)

```json
{
  "message": "useState 사용법은?",
  "video_context": { ... },
  "chat_history": [ ... ],
  "stream": true
}
```

#### Response (Streaming)

**Server-Sent Events (SSE) 형식:**

```
data: {"content": "use"}

data: {"content": "State"}

data: {"content": "는"}

...

data: [DONE]
```

---

## 🎨 Data Structures

### ContentBlock

블록 단위 메타데이터 (출처 추적용)

```typescript
{
  block_id: string;      // Notion 블록 ID
  section: string | null; // 상위 헤딩 제목
  type: string;          // "paragraph" | "heading_1" | "heading_2" | ...
  text: string;          // 블록 텍스트
  depth: number;         // 들여쓰기 깊이 (0부터 시작)
  url: string;           // 블록 직접 링크 (페이지URL#blockid)
}
```

### NotionPageInfo

```typescript
{
  id: string;
  title: string;
  url: string;
  content: string;              // 전체 텍스트 (벡터 DB용)
  content_length: number;
  content_blocks: ContentBlock[]; // 구조화된 블록 정보
}
```

---

## 🚀 Usage Examples

### 1. 페이지 선택 플로우 (경량)

```javascript
// Step 1: 메타데이터만 빠르게 가져오기
const response = await fetch('/api/v1/notion/search/metadata', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    access_token: 'your_token',
    query: '',
    page_size: 50
  })
});

const { pages } = await response.json();
// pages[].content_blocks = [] (빈 배열)

// Step 2: 사용자가 페이지 선택

// Step 3: 선택된 페이지의 content만 가져오기
const contentResponse = await fetch('/api/v1/notion/pages/content', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    access_token: 'your_token',
    page_ids: selectedPageIds
  })
});

const { pages: pagesWithContent } = await contentResponse.json();
// pages[].content_blocks = [...] (전체 블록 정보)
```

### 2. 챗봇 with 출처 표시

```javascript
const videoContext = {
  video_title: "React Tutorial",
  video_channel: "Tech Channel",
  video_summary: "React basics",
  transcript: "[00:00] Introduction...",
  related_docs: pagesWithContent.map(page => ({
    id: page.id,
    title: page.title,
    url: page.url,
    content: page.content,
    content_blocks: page.content_blocks  // ← 출처 추적을 위해 필수
  }))
};

const response = await fetch('/api/v1/chat', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    message: "useState는 어떻게 사용하나요?",
    video_context: videoContext,
    chat_history: [],
    stream: true
  })
});

// SSE 스트리밍 처리
const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
  const { done, value } = await reader.read();
  if (done) break;

  const chunk = decoder.decode(value);
  const lines = chunk.split('\n');

  for (const line of lines) {
    if (line.startsWith('data: ')) {
      const data = line.slice(6);
      if (data === '[DONE]') return;

      const parsed = JSON.parse(data);
      console.log(parsed.content); // "useState는..."
    }
  }
}
```

---

## ⚡ Performance Tips

### 1. 페이지 로딩 최적화

❌ **느림:**
```javascript
// 전체 content를 한 번에 가져오기
const pages = await searchNotionPages(token, '', 50);
```

✅ **빠름:**
```javascript
// 1. 메타데이터만 먼저
const pages = await searchNotionPagesMetadata(token, '', 50);

// 2. 선택 완료 후 content 가져오기
const pagesWithContent = await fetchPagesContent(token, selectedIds);
```

### 2. 챗봇 프롬프트 크기 제어

자동으로 다음 제한이 적용됩니다:
- 섹션당 최대 3개 블록
- 최대 5개 섹션
- 블록당 200자 제한

필요 시 `server/app/agents/chatbot/graph.py`의 `build_system_message` 함수에서 조절 가능합니다.

---

## 🔒 Authentication

### Notion OAuth Flow

1. **인증 URL 받기**
   ```
   GET /api/v1/notion/auth
   ```

2. **사용자가 Notion에서 권한 승인**

3. **콜백 받기**
   ```
   GET /api/v1/notion/callback?code=AUTH_CODE
   ```

4. **Access Token 사용**
   ```
   POST /api/v1/notion/search/metadata
   {
     "access_token": "obtained_token",
     ...
   }
   ```

---

## 🐛 Error Handling

### Common Error Responses

```json
{
  "success": false,
  "error": "Error description",
  ...
}
```

### HTTP Status Codes

- `200 OK` - 성공
- `400 Bad Request` - 잘못된 요청
- `401 Unauthorized` - 인증 실패
- `404 Not Found` - 리소스 없음
- `500 Internal Server Error` - 서버 오류

---

## 📝 Notes

### content vs content_blocks

- **content**: 전체 텍스트 (벡터 DB 임베딩용)
- **content_blocks**: 구조화된 블록 정보 (출처 추적용)

둘 다 제공하므로 용도에 맞게 사용하세요.

### Block URL Format

```
https://notion.so/{page_id}#{block_id_without_hyphens}
```

예시:
```
Page URL: https://notion.so/abc-123-def
Block ID: block-456-ghi
Block URL: https://notion.so/abc-123-def#block456ghi
```

Notion에서 해당 블록으로 직접 이동 가능합니다.
