# 벡터 DB 통합 가이드

Notion 블록 메타데이터를 활용한 RAG 시스템 구축 가이드

---

## 📌 개요

MindBridge는 Notion 페이지의 각 블록마다 메타데이터를 추적하여, 벡터 DB 검색 시 **정확한 출처를 표시**할 수 있도록 설계되었습니다.

### 핵심 개념

```
Notion Page
  └─ Block 1 (id: abc, section: "Introduction")
  └─ Block 2 (id: def, section: "Introduction")
  └─ Block 3 (id: ghi, section: "Main Content")
       └─ Embedding → Vector DB
       └─ Metadata → 출처 추적
```

---

## 🎯 데이터 구조

### ContentBlock 스키마

```python
@dataclass
class ContentBlock:
    block_id: str           # Notion 블록 ID (고유)
    section: str | None     # 상위 헤딩 제목 (섹션명)
    type: str              # 블록 타입 (paragraph, heading_1 등)
    text: str              # 블록 텍스트
    depth: int             # 들여쓰기 깊이 (0부터 시작)
    url: str               # 블록 직접 링크 (클릭 시 해당 블록으로 이동)
```

### 실제 데이터 예시

```json
{
  "id": "react-hooks-page",
  "title": "React Hooks 학습 노트",
  "url": "https://notion.so/react-hooks-page",
  "content": "- Introduction\n  useState는...\n- Advanced\n  useEffect는...",
  "content_blocks": [
    {
      "block_id": "block-001",
      "section": null,
      "type": "heading_1",
      "text": "Introduction",
      "depth": 0,
      "url": "https://notion.so/react-hooks-page#block001"
    },
    {
      "block_id": "block-002",
      "section": "Introduction",
      "type": "paragraph",
      "text": "useState는 함수형 컴포넌트에서 상태를 관리하는 Hook입니다.",
      "depth": 1,
      "url": "https://notion.so/react-hooks-page#block002"
    },
    {
      "block_id": "block-003",
      "section": null,
      "type": "heading_1",
      "text": "Advanced",
      "depth": 0,
      "url": "https://notion.so/react-hooks-page#block003"
    },
    {
      "block_id": "block-004",
      "section": "Advanced",
      "type": "paragraph",
      "text": "useEffect는 사이드 이펙트를 처리하는 Hook입니다.",
      "depth": 1,
      "url": "https://notion.so/react-hooks-page#block004"
    }
  ]
}
```

---

## 🔧 벡터 DB 통합 전략

### 1. Chunking 전략 (권장)

#### 옵션 A: 블록 단위 Chunking (추천 ⭐)

**장점:**
- 정확한 출처 추적
- 메타데이터 활용 용이
- Notion 구조 그대로 반영

**구현:**
```python
def chunk_by_blocks(page: NotionPage) -> list[dict]:
    """블록 단위로 chunking"""
    chunks = []

    for block in page.content_blocks:
        # 헤딩은 스킵 (내용 없음)
        if block.type.startswith("heading_"):
            continue

        # 텍스트가 너무 짧으면 스킵
        if len(block.text.strip()) < 20:
            continue

        chunks.append({
            "text": block.text,
            "metadata": {
                "page_id": page.id,
                "page_title": page.title,
                "page_url": page.url,
                "block_id": block.block_id,
                "section": block.section,
                "type": block.type,
                "depth": block.depth,
                "block_url": block.url,
            }
        })

    return chunks
```

#### 옵션 B: 섹션 단위 Chunking

**장점:**
- 더 많은 컨텍스트
- 의미 단위 구분

**구현:**
```python
def chunk_by_sections(page: NotionPage) -> list[dict]:
    """섹션 단위로 chunking"""
    sections = {}

    for block in page.content_blocks:
        section = block.section or "기타"

        if section not in sections:
            sections[section] = {
                "texts": [],
                "block_ids": [],
                "block_urls": []
            }

        if not block.type.startswith("heading_"):
            sections[section]["texts"].append(block.text)
            sections[section]["block_ids"].append(block.block_id)
            sections[section]["block_urls"].append(block.url)

    chunks = []
    for section_name, data in sections.items():
        if not data["texts"]:
            continue

        chunks.append({
            "text": "\n".join(data["texts"]),
            "metadata": {
                "page_id": page.id,
                "page_title": page.title,
                "page_url": page.url,
                "section": section_name,
                "block_ids": data["block_ids"],  # 리스트
                "block_urls": data["block_urls"],  # 리스트
            }
        })

    return chunks
```

#### 옵션 C: 고정 크기 Chunking (기존 방식 호환)

**장점:**
- 기존 시스템과 호환
- 토큰 수 제어 용이

**구현:**
```python
def chunk_by_tokens(page: NotionPage, max_tokens: int = 512) -> list[dict]:
    """고정 크기로 chunking"""
    from langchain.text_splitter import RecursiveCharacterTextSplitter

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=max_tokens,
        chunk_overlap=50,
        separators=["\n\n", "\n", " ", ""]
    )

    chunks = text_splitter.split_text(page.content)

    result = []
    for i, chunk_text in enumerate(chunks):
        # 해당 chunk가 어느 블록들에 속하는지 찾기
        relevant_blocks = []
        for block in page.content_blocks:
            if block.text in chunk_text:
                relevant_blocks.append(block)

        # 가장 관련성 높은 블록의 메타데이터 사용
        primary_block = relevant_blocks[0] if relevant_blocks else None

        result.append({
            "text": chunk_text,
            "metadata": {
                "page_id": page.id,
                "page_title": page.title,
                "page_url": page.url,
                "chunk_index": i,
                "block_id": primary_block.block_id if primary_block else None,
                "section": primary_block.section if primary_block else None,
                "block_url": primary_block.url if primary_block else page.url,
            }
        })

    return result
```

---

## 💾 벡터 DB 저장

### Pinecone 예시

```python
from pinecone import Pinecone
from openai import OpenAI

# 초기화
pc = Pinecone(api_key="your-api-key")
index = pc.Index("mindbridge")
openai_client = OpenAI()

def embed_and_store(chunks: list[dict]):
    """임베딩 후 벡터 DB에 저장"""

    for chunk in chunks:
        # OpenAI 임베딩 생성
        response = openai_client.embeddings.create(
            model="text-embedding-3-small",
            input=chunk["text"]
        )
        embedding = response.data[0].embedding

        # Pinecone에 저장
        index.upsert(
            vectors=[
                {
                    "id": f"{chunk['metadata']['page_id']}_{chunk['metadata']['block_id']}",
                    "values": embedding,
                    "metadata": chunk["metadata"]
                }
            ]
        )

# 사용 예시
from app.services.notion import fetch_pages_with_content

pages = await fetch_pages_with_content(access_token, "", page_size=10)

for page in pages:
    chunks = chunk_by_blocks(page)
    embed_and_store(chunks)
```

---

## 🔍 검색 및 활용

### 1. 벡터 검색

```python
def search_similar(query: str, top_k: int = 5):
    """유사도 검색"""

    # 쿼리 임베딩
    response = openai_client.embeddings.create(
        model="text-embedding-3-small",
        input=query
    )
    query_embedding = response.data[0].embedding

    # Pinecone 검색
    results = index.query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True
    )

    return results
```

### 2. 검색 결과 포맷팅

```python
def format_search_results(results):
    """검색 결과를 챗봇 프롬프트에 사용 가능한 형태로 변환"""

    formatted = []
    for match in results.matches:
        metadata = match.metadata

        formatted.append({
            "score": match.score,
            "page_title": metadata.get("page_title"),
            "section": metadata.get("section"),
            "text": metadata.get("text", ""),  # 원본 텍스트
            "source_url": metadata.get("block_url"),
        })

    return formatted

# 챗봇 프롬프트에 포함
def create_rag_prompt(query: str, search_results: list):
    """RAG 프롬프트 생성"""

    context = "## 관련 문서\n\n"
    for result in search_results:
        context += f"### {result['page_title']}"
        if result['section']:
            context += f" > {result['section']}"
        context += "\n"
        context += f"{result['text']}\n"
        context += f"(출처: {result['source_url']})\n\n"

    prompt = f"{context}\n\n질문: {query}"
    return prompt
```

---

## 🎨 프론트엔드 통합

### 챗봇 응답에서 출처 링크 표시

```javascript
// 챗봇 응답 파싱
function parseSourceLinks(message) {
  // "(출처: URL)" 패턴 찾기
  const sourcePattern = /\(출처: (https:\/\/notion\.so\/[^\)]+)\)/g;

  let match;
  const sources = [];

  while ((match = sourcePattern.exec(message)) !== null) {
    sources.push(match[1]);
  }

  return sources;
}

// UI 렌더링
function ChatMessage({ message }) {
  const sources = parseSourceLinks(message.content);

  return (
    <div className="chat-message">
      <p>{message.content}</p>

      {sources.length > 0 && (
        <div className="sources">
          <h4>📚 출처</h4>
          {sources.map((url, i) => (
            <a
              key={i}
              href={url}
              target="_blank"
              rel="noopener noreferrer"
              className="source-link"
            >
              Notion에서 보기 →
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
```

---

## 📊 메타데이터 필드 정리

### 필수 필드

| 필드 | 타입 | 설명 | 예시 |
|------|------|------|------|
| `page_id` | string | 페이지 ID | `"abc-123-def"` |
| `page_title` | string | 페이지 제목 | `"React 학습 노트"` |
| `page_url` | string | 페이지 URL | `"https://notion.so/abc-123-def"` |
| `block_id` | string | 블록 ID | `"block-456-ghi"` |
| `block_url` | string | 블록 직접 링크 | `"https://notion.so/abc-123-def#block456ghi"` |

### 선택 필드

| 필드 | 타입 | 설명 | 활용 |
|------|------|------|------|
| `section` | string \| null | 섹션 제목 | 출처 표시 상세화 |
| `type` | string | 블록 타입 | 필터링 (코드 블록만 검색 등) |
| `depth` | int | 들여쓰기 깊이 | 계층 구조 파악 |

---

## 🚀 구현 체크리스트

### Phase 1: 기본 RAG (필수)

- [ ] Notion 페이지 가져오기 (`/api/v1/notion/search/metadata` + `/pages/content`)
- [ ] 블록 단위 chunking 구현
- [ ] 벡터 DB에 저장 (block_id, page_title, block_url 포함)
- [ ] 유사도 검색 구현
- [ ] 챗봇 프롬프트에 검색 결과 포함

### Phase 2: 출처 표시 (권장)

- [ ] 검색 결과에 block_url 포함
- [ ] 챗봇 응답에 출처 링크 자동 추가
- [ ] 프론트엔드에서 출처 링크 클릭 가능하게

### Phase 3: 고급 기능 (선택)

- [ ] 섹션별 필터링
- [ ] 블록 타입별 필터링
- [ ] 관련도 순위 조정 (Re-ranking)
- [ ] 하이브리드 검색 (벡터 + 키워드)

---

## 💡 Best Practices

### 1. Chunking 크기 조절

```python
# 블록 텍스트가 너무 길면 분할
MAX_BLOCK_LENGTH = 500

def smart_chunk_blocks(blocks: list[ContentBlock]) -> list[dict]:
    chunks = []

    for block in blocks:
        if len(block.text) <= MAX_BLOCK_LENGTH:
            # 그대로 저장
            chunks.append(create_chunk(block))
        else:
            # 긴 블록은 문장 단위로 분할
            sentences = split_into_sentences(block.text)
            for sentence in sentences:
                chunks.append(create_chunk(block, text_override=sentence))

    return chunks
```

### 2. 메타데이터 인덱싱

Pinecone 등에서 필터링을 위해 메타데이터 인덱싱:

```python
# Pinecone 인덱스 생성 시
pc.create_index(
    name="mindbridge",
    dimension=1536,
    metric="cosine",
    spec=ServerlessSpec(
        cloud="aws",
        region="us-east-1"
    )
)

# 메타데이터 필터 사용
results = index.query(
    vector=query_embedding,
    top_k=5,
    filter={
        "page_id": {"$eq": "specific-page"},
        "section": {"$eq": "Introduction"}
    }
)
```

### 3. 캐싱

```python
from functools import lru_cache

@lru_cache(maxsize=100)
def get_embeddings(text: str):
    """임베딩 캐싱으로 API 호출 줄이기"""
    response = openai_client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )
    return response.data[0].embedding
```

---

## 🔄 업데이트 전략

### Notion 페이지 변경 시

```python
async def update_page_embeddings(page_id: str, access_token: str):
    """특정 페이지의 임베딩 업데이트"""

    # 1. 기존 벡터 삭제
    index.delete(filter={"page_id": page_id})

    # 2. 최신 데이터 가져오기
    page = await fetch_page_content_by_id(access_token, page_id)

    # 3. 재임베딩 및 저장
    chunks = chunk_by_blocks(page)
    embed_and_store(chunks)
```

---

## 📞 문의 및 지원

벡터 DB 통합 관련 질문이 있으시면:
- 이슈 생성: GitHub Issues
- 문서 업데이트 제안: Pull Request

---

## 📚 참고 자료

- [Pinecone Documentation](https://docs.pinecone.io/)
- [OpenAI Embeddings Guide](https://platform.openai.com/docs/guides/embeddings)
- [LangChain Text Splitters](https://python.langchain.com/docs/modules/data_connection/document_transformers/)
