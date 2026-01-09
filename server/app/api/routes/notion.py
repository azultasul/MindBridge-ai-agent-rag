"""Notion API 라우트"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse

from app.api.schemas.notion import (
    NotionAuthResponse,
    NotionTokenResponse,
    NotionSearchRequest,
    NotionSearchResponse,
    NotionPageInfo,
    NotionContentSearchRequest,
    NotionContentSearchResponse,
    NotionContentSearchResult,
    NotionPageContentRequest,
)
from app.services.notion import (
    get_auth_url,
    exchange_code_for_token,
    fetch_pages_with_content,
    fetch_pages_metadata_only,
    fetch_page_content_by_id,
    search_content,
)

router = APIRouter(prefix="/api/v1/notion", tags=["notion"])


@router.get("/auth", response_model=NotionAuthResponse)
async def get_notion_auth_url() -> NotionAuthResponse:
    """Notion OAuth 인증 URL 반환

    클라이언트는 이 URL로 사용자를 리다이렉트하여 Notion 인증을 진행합니다.
    """
    auth_url = get_auth_url()
    return NotionAuthResponse(auth_url=auth_url)


@router.get("/login")
async def notion_login():
    """Notion OAuth 로그인 페이지로 리다이렉트

    브라우저에서 직접 접근하면 Notion 인증 페이지로 이동합니다.
    """
    auth_url = get_auth_url()
    return RedirectResponse(auth_url)


@router.get("/callback")
async def notion_callback(code: str):
    """Notion OAuth 콜백 처리

    Notion 인증 완료 후 authorization code를 받아 access token으로 교환합니다.
    """
    try:
        token_data = await exchange_code_for_token(code)

        return NotionTokenResponse(
            access_token=token_data["access_token"],
            workspace_name=token_data.get("workspace_name", ""),
            workspace_id=token_data.get("workspace_id", ""),
            bot_id=token_data.get("bot_id", ""),
        )

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/search", response_model=NotionSearchResponse)
async def search_notion_pages(request: NotionSearchRequest) -> NotionSearchResponse:
    """Notion 페이지 검색 및 본문 내용 가져오기

    access_token을 사용하여 사용자의 Notion 페이지를 검색하고,
    각 페이지의 본문 내용까지 추출하여 반환합니다.
    """
    try:
        pages = await fetch_pages_with_content(
            access_token=request.access_token,
            query=request.query,
            page_size=request.page_size,
        )

        page_infos = [
            NotionPageInfo(
                id=page.id,
                title=page.title,
                url=page.url,
                content=page.content,
                content_length=len(page.content),
                content_blocks=[
                    {
                        "block_id": block.block_id,
                        "section": block.section,
                        "type": block.type,
                        "text": block.text,
                        "depth": block.depth,
                        "url": block.url,
                    }
                    for block in page.content_blocks
                ],
            )
            for page in pages
        ]

        return NotionSearchResponse(
            success=True,
            pages=page_infos,
            total_count=len(page_infos),
            error=None,
        )

    except Exception as e:
        return NotionSearchResponse(
            success=False,
            pages=[],
            total_count=0,
            error=str(e),
        )


@router.post("/search/metadata", response_model=NotionSearchResponse)
async def search_notion_pages_metadata(
    request: NotionSearchRequest,
) -> NotionSearchResponse:
    """Notion 페이지 검색 (메타데이터만, 빠름)

    access_token을 사용하여 사용자의 Notion 페이지를 검색하되,
    본문 내용은 제외하고 메타데이터(ID, 제목, URL)만 가져옵니다.
    전체 페이지 목록을 빠르게 불러올 때 사용하세요.
    """
    try:
        pages = await fetch_pages_metadata_only(
            access_token=request.access_token,
            query=request.query,
            page_size=request.page_size,
        )

        page_infos = [
            NotionPageInfo(
                id=page.id,
                title=page.title,
                url=page.url,
                content="",
                content_length=0,
                content_blocks=[],
            )
            for page in pages
        ]

        return NotionSearchResponse(
            success=True,
            pages=page_infos,
            total_count=len(page_infos),
            error=None,
        )

    except Exception as e:
        return NotionSearchResponse(
            success=False,
            pages=[],
            total_count=0,
            error=str(e),
        )


@router.post("/search/content", response_model=NotionContentSearchResponse)
async def search_notion_content(
    request: NotionContentSearchRequest,
) -> NotionContentSearchResponse:
    """Notion 페이지 본문에서 키워드 검색

    모든 페이지를 가져온 후 본문 내용에서 키워드를 검색합니다.
    매칭된 페이지와 스니펫을 반환합니다.
    """
    try:
        results = await search_content(
            access_token=request.access_token,
            keyword=request.keyword,
            page_size=request.page_size,
        )

        search_results = [
            NotionContentSearchResult(
                id=result.page.id,
                title=result.page.title,
                url=result.page.url,
                snippet=result.snippet,
                content=result.page.content,
                content_length=len(result.page.content),
                content_blocks=[
                    {
                        "block_id": block.block_id,
                        "section": block.section,
                        "type": block.type,
                        "text": block.text,
                        "depth": block.depth,
                        "url": block.url,
                    }
                    for block in result.page.content_blocks
                ],
            )
            for result in results
        ]

        return NotionContentSearchResponse(
            success=True,
            results=search_results,
            total_count=len(search_results),
            error=None,
        )

    except Exception as e:
        return NotionContentSearchResponse(
            success=False,
            results=[],
            total_count=0,
            error=str(e),
        )


@router.post("/pages/content", response_model=NotionSearchResponse)
async def fetch_pages_content(
    request: NotionPageContentRequest,
) -> NotionSearchResponse:
    """특정 페이지들의 본문 내용 가져오기

    페이지 ID 목록을 받아 각 페이지의 본문 내용을 가져옵니다.
    페이지 선택 완료 시 선택된 페이지들의 content를 로드할 때 사용하세요.
    """
    try:
        pages = []
        for page_id in request.page_ids:
            try:
                page = await fetch_page_content_by_id(
                    access_token=request.access_token,
                    page_id=page_id,
                )
                pages.append(page)
            except Exception as e:
                # 개별 페이지 오류는 무시하고 계속 진행
                print(f"Failed to fetch page {page_id}: {e}")
                continue

        page_infos = [
            NotionPageInfo(
                id=page.id,
                title=page.title,
                url=page.url,
                content=page.content,
                content_length=len(page.content),
                content_blocks=[
                    {
                        "block_id": block.block_id,
                        "section": block.section,
                        "type": block.type,
                        "text": block.text,
                        "depth": block.depth,
                        "url": block.url,
                    }
                    for block in page.content_blocks
                ],
            )
            for page in pages
        ]

        return NotionSearchResponse(
            success=True,
            pages=page_infos,
            total_count=len(page_infos),
            error=None,
        )

    except Exception as e:
        return NotionSearchResponse(
            success=False,
            pages=[],
            total_count=0,
            error=str(e),
        )
