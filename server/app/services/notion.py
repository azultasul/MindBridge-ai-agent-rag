"""
Notion API 서비스
- OAuth 토큰 발급
- 페이지 검색
- 블록 내용 추출
"""

import base64
from dataclasses import dataclass
from urllib.parse import urlencode

import httpx

from app.core.config import settings


NOTION_API_VERSION = "2022-06-28"
NOTION_API_BASE = "https://api.notion.com/v1"


@dataclass
class ContentBlock:
    """블록 단위 콘텐츠 (출처 추적용)"""
    block_id: str
    section: str | None  # 상위 헤딩 제목
    type: str  # "heading_1", "paragraph", "bulleted_list_item" 등
    text: str
    depth: int  # 들여쓰기 깊이
    url: str  # block_id 포함된 Notion URL


@dataclass
class NotionPage:
    """Notion 페이지 정보"""
    id: str
    title: str
    url: str
    content: str  # 전체 텍스트 (벡터 DB용)
    content_blocks: list[ContentBlock]  # 구조화된 블록 정보 (출처 추적용)


def get_auth_url() -> str:
    """Notion OAuth 인증 URL 생성"""
    params = {
        "client_id": settings.NOTION_CLIENT_ID,
        "response_type": "code",
        "owner": "user",
        "redirect_uri": settings.NOTION_REDIRECT_URI,
    }
    return f"{NOTION_API_BASE}/oauth/authorize?{urlencode(params)}"


async def exchange_code_for_token(code: str) -> dict:
    """authorization code를 access token으로 교환"""
    auth_str = f"{settings.NOTION_CLIENT_ID}:{settings.NOTION_CLIENT_SECRET}"
    auth_b64 = base64.b64encode(auth_str.encode("ascii")).decode("ascii")

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{NOTION_API_BASE}/oauth/token",
            json={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": settings.NOTION_REDIRECT_URI,
            },
            headers={
                "Authorization": f"Basic {auth_b64}",
                "Content-Type": "application/json",
                "Notion-Version": NOTION_API_VERSION,
            },
        )

        if response.status_code != 200:
            raise Exception(f"Token exchange failed: {response.text}")

        return response.json()


def _get_headers(access_token: str) -> dict:
    """Notion API 헤더 생성"""
    return {
        "Authorization": f"Bearer {access_token}",
        "Notion-Version": NOTION_API_VERSION,
        "Content-Type": "application/json",
    }


async def search_pages(
    access_token: str,
    query: str = "",
    page_size: int = 10,
) -> list[dict]:
    """Notion 페이지 검색"""
    headers = _get_headers(access_token)

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{NOTION_API_BASE}/search",
            headers=headers,
            json={
                "query": query,
                "page_size": page_size,
                "filter": {"property": "object", "value": "page"},
            },
        )

        if response.status_code != 200:
            raise Exception(f"Search failed: {response.text}")

        return response.json().get("results", [])


async def get_blocks_recursive(
    access_token: str,
    block_id: str,
    page_url: str,
    depth: int = 0,
    max_depth: int = 5,
    current_section: str | None = None,
) -> tuple[list[str], list[ContentBlock]]:
    """재귀적으로 모든 하위 블록을 탐색하여 텍스트 + 메타데이터 추출

    Returns:
        (all_text, all_blocks): 텍스트 리스트와 ContentBlock 리스트
    """
    if depth > max_depth:
        return [], []

    all_text = []
    all_blocks = []
    headers = _get_headers(access_token)
    url = f"{NOTION_API_BASE}/blocks/{block_id}/children"
    params = {"page_size": 100}

    async with httpx.AsyncClient() as client:
        while True:
            response = await client.get(url, headers=headers, params=params)

            if response.status_code != 200:
                break

            data = response.json()
            blocks = data.get("results", [])

            for block in blocks:
                # 1. 현재 블록의 정보 추출
                b_type = block.get("type")
                b_id = block.get("id", "")
                text_content = ""

                # 텍스트가 있는 블록 타입들
                if b_type in block and "rich_text" in block[b_type]:
                    rich_text = block[b_type]["rich_text"]
                    text_content = "".join(
                        rt.get("plain_text", "") for rt in rich_text
                    )

                # 헤딩인 경우 현재 섹션 업데이트
                if b_type in ["heading_1", "heading_2", "heading_3"] and text_content:
                    current_section = text_content

                # 들여쓰기 시각화 (기존 content용)
                indent = "  " * depth
                if text_content:
                    all_text.append(f"{indent}- {text_content}")

                    # 블록 메타데이터 추가 (출처 추적용)
                    block_url = f"{page_url}#{b_id.replace('-', '')}"
                    all_blocks.append(ContentBlock(
                        block_id=b_id,
                        section=current_section,
                        type=b_type,
                        text=text_content,
                        depth=depth,
                        url=block_url,
                    ))

                # 2. 하위 블록이 있으면 재귀 호출
                if block.get("has_children", False):
                    child_texts, child_blocks = await get_blocks_recursive(
                        access_token, block["id"], page_url, depth + 1, max_depth, current_section
                    )
                    all_text.extend(child_texts)
                    all_blocks.extend(child_blocks)

            # 3. Pagination 처리
            if data.get("has_more"):
                params["start_cursor"] = data.get("next_cursor")
            else:
                break

    return all_text, all_blocks


def extract_page_title(page: dict) -> str:
    """페이지에서 제목 추출"""
    if "properties" in page:
        for prop in page["properties"].values():
            if prop.get("type") == "title" and prop.get("title"):
                return prop["title"][0].get("plain_text", "무제")
    return "무제"


async def get_page_with_content(
    access_token: str,
    page: dict,
) -> NotionPage:
    """페이지 정보와 본문 내용을 함께 가져오기"""
    page_id = page["id"]
    title = extract_page_title(page)
    url = page.get("url", "")

    # 본문 내용 + 블록 메타데이터 추출
    content_list, content_blocks = await get_blocks_recursive(
        access_token, page_id, url
    )
    content = "\n".join(content_list)

    return NotionPage(
        id=page_id,
        title=title,
        url=url,
        content=content,
        content_blocks=content_blocks,
    )


async def fetch_pages_metadata_only(
    access_token: str,
    query: str = "",
    page_size: int = 50,
) -> list[NotionPage]:
    """페이지 메타데이터만 가져오기 (content 제외 - 빠름)"""
    pages = await search_pages(access_token, query, page_size)

    results = []
    for page in pages:
        page_id = page["id"]
        title = extract_page_title(page)
        url = page.get("url", "")

        # content는 빈 문자열로 설정 (나중에 필요할 때만 가져옴)
        results.append(
            NotionPage(
                id=page_id,
                title=title,
                url=url,
                content="",
                content_blocks=[],
            )
        )

    return results


async def fetch_pages_with_content(
    access_token: str,
    query: str = "",
    page_size: int = 10,
) -> list[NotionPage]:
    """페이지 검색 후 본문 내용까지 가져오기"""
    pages = await search_pages(access_token, query, page_size)

    results = []
    for page in pages:
        notion_page = await get_page_with_content(access_token, page)
        results.append(notion_page)

    return results


async def fetch_page_content_by_id(
    access_token: str,
    page_id: str,
) -> NotionPage:
    """특정 페이지의 content만 가져오기"""
    # 페이지 정보 먼저 가져오기
    headers = _get_headers(access_token)
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{NOTION_API_BASE}/pages/{page_id}",
            headers=headers,
        )

        if response.status_code != 200:
            raise Exception(f"Failed to fetch page: {response.text}")

        page = response.json()

    # content까지 포함하여 반환
    return await get_page_with_content(access_token, page)


def extract_snippet(content: str, keyword: str, context_chars: int = 50) -> str:
    """키워드 주변 텍스트 스니펫 추출"""
    content_lower = content.lower()
    keyword_lower = keyword.lower()

    idx = content_lower.find(keyword_lower)
    if idx == -1:
        return ""

    start = max(0, idx - context_chars)
    end = min(len(content), idx + len(keyword) + context_chars)

    snippet = content[start:end]

    # 앞뒤에 ... 추가
    if start > 0:
        snippet = "..." + snippet
    if end < len(content):
        snippet = snippet + "..."

    return snippet


@dataclass
class ContentSearchResult:
    """본문 검색 결과"""
    page: NotionPage
    snippet: str


async def search_content(
    access_token: str,
    keyword: str,
    page_size: int = 100,
) -> list[ContentSearchResult]:
    """본문 내용에서 키워드 검색

    1. 모든 페이지 가져오기
    2. 각 페이지 본문 추출
    3. 키워드 매칭 필터링
    4. 매칭 스니펫 포함하여 반환
    """
    if not keyword.strip():
        return []

    # 1. 전체 페이지 가져오기
    pages = await search_pages(access_token, query="", page_size=page_size)

    # 2. 각 페이지 본문 추출 + 키워드 매칭
    matched_pages = []
    for page in pages:
        notion_page = await get_page_with_content(access_token, page)

        # 대소문자 무시 검색
        if keyword.lower() in notion_page.content.lower():
            # 매칭 스니펫 추출
            snippet = extract_snippet(notion_page.content, keyword, context_chars=50)
            matched_pages.append(
                ContentSearchResult(page=notion_page, snippet=snippet)
            )

    return matched_pages
