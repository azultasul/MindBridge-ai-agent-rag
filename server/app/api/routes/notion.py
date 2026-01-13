"""Notion API 라우트"""

from urllib.parse import urlencode

from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import RedirectResponse

from app.core.config import settings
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
    NotionDatabaseInfo,
    NotionDatabaseListRequest,
    NotionDatabaseListResponse,
    NotionSchemaRequest,
    NotionSchemaResponse,
    NotionPropertyInfo,
    NotionPropertyOption,
    NotionCreatePageRequest,
    NotionCreatePageResponse,
    NotionSyncPagesRequest,
    NotionSyncAllPagesRequest,
    NotionSyncPagesResponse,
    NotionSyncStatusResponse,
)
from app.services.notion import (
    get_auth_url,
    exchange_code_for_token,
    fetch_pages_with_content,
    fetch_pages_metadata_only,
    fetch_page_content_by_id,
    search_content,
    get_databases,
    get_database_schema,
    create_database_page,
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
async def notion_callback(
    background_tasks: BackgroundTasks,
    code: str | None = None,
    error: str | None = None,
):
    """Notion OAuth 콜백 처리

    Notion 인증 완료 후 authorization code를 받아 access token으로 교환하고,
    자동으로 노션 문서를 벡터 DB에 저장한 후 프론트엔드로 리다이렉트합니다.
    """
    from app.services.sync_status import SyncStatusStore
    from app.services.notion_sync import sync_all_notion_pages_to_vector_db

    frontend_callback = f"{settings.FRONTEND_URL}/notion-callback"

    if error:
        params = urlencode({"error": error})
        return RedirectResponse(f"{frontend_callback}?{params}")

    if not code:
        params = urlencode({"error": "missing_code"})
        return RedirectResponse(f"{frontend_callback}?{params}")

    try:
        token_data = await exchange_code_for_token(code)
        print(f"[Notion OAuth] Token exchange successful. Response keys: {list(token_data.keys())}")

        access_token = token_data["access_token"]

        # Notion API 응답에서 workspace 정보 추출
        workspace_name = token_data.get("workspace_name", "")
        workspace_id = token_data.get("workspace_id", "")

        # 새로운 API 형식도 지원
        if not workspace_name and "owner" in token_data:
            workspace = token_data.get("owner", {})
            if workspace.get("type") == "workspace":
                workspace_name = workspace.get("workspace", {}).get("name", "")

        # 자동으로 노션 문서 → 벡터 DB 저장 시작
        status_store = SyncStatusStore()
        task_id = status_store.create_task(total=0)

        background_tasks.add_task(
            sync_all_notion_pages_to_vector_db,
            task_id,
            access_token,
        )

        print(f"[Notion OAuth] 벡터 DB 저장 시작: task_id={task_id}")

        params = urlencode({
            "access_token": access_token,
            "workspace_name": workspace_name,
            "workspace_id": workspace_id,
            "sync_task_id": task_id,
        })
        return RedirectResponse(f"{frontend_callback}?{params}")

    except Exception as e:
        params = urlencode({"error": str(e)})
        return RedirectResponse(f"{frontend_callback}?{params}")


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


@router.post("/databases", response_model=NotionDatabaseListResponse)
async def list_notion_databases(
    request: NotionDatabaseListRequest,
) -> NotionDatabaseListResponse:
    """사용자가 접근 가능한 Notion 데이터베이스 목록 조회"""
    try:
        databases = await get_databases(access_token=request.access_token)

        database_infos = [
            NotionDatabaseInfo(
                id=db.id,
                title=db.title,
                url=db.url,
            )
            for db in databases
        ]

        return NotionDatabaseListResponse(
            success=True,
            databases=database_infos,
            total_count=len(database_infos),
            error=None,
        )

    except Exception as e:
        return NotionDatabaseListResponse(
            success=False,
            databases=[],
            total_count=0,
            error=str(e),
        )


@router.post("/databases/schema", response_model=NotionSchemaResponse)
async def get_notion_database_schema(
    request: NotionSchemaRequest,
) -> NotionSchemaResponse:
    """데이터베이스 스키마(속성 목록) 조회"""
    try:
        properties = await get_database_schema(
            access_token=request.access_token,
            database_id=request.database_id,
        )

        property_infos = [
            NotionPropertyInfo(
                id=prop.id,
                name=prop.name,
                type=prop.type,
                options=[
                    NotionPropertyOption(name=opt["name"], color=opt.get("color", ""))
                    for opt in prop.options
                ] if prop.options else None,
            )
            for prop in properties
        ]

        return NotionSchemaResponse(
            success=True,
            properties=property_infos,
            error=None,
        )

    except Exception as e:
        return NotionSchemaResponse(
            success=False,
            properties=[],
            error=str(e),
        )


@router.post("/pages", response_model=NotionCreatePageResponse)
async def create_notion_page(
    request: NotionCreatePageRequest,
) -> NotionCreatePageResponse:
    """Notion 데이터베이스에 새 페이지 생성

    마크다운 형식의 본문 내용을 Notion 블록으로 변환하여 저장합니다.
    사용자 지정 속성도 함께 저장할 수 있습니다.
    """
    try:
        # properties를 dict 형태로 변환
        custom_properties = None
        if request.properties:
            custom_properties = {
                name: {"type": prop.type, "value": prop.value}
                for name, prop in request.properties.items()
            }

        result = await create_database_page(
            access_token=request.access_token,
            database_id=request.database_id,
            title=request.title,
            markdown_content=request.markdown_content,
            custom_properties=custom_properties,
        )

        return NotionCreatePageResponse(
            success=True,
            page_id=result["id"],
            page_url=result["url"],
            error=None,
        )

    except Exception as e:
        return NotionCreatePageResponse(
            success=False,
            page_id=None,
            page_url=None,
            error=str(e),
        )


@router.post("/sync-pages", response_model=NotionSyncPagesResponse)
async def sync_notion_pages(
    request: NotionSyncPagesRequest,
    background_tasks: BackgroundTasks,
) -> NotionSyncPagesResponse:
    """노션 페이지들을 백그라운드에서 벡터 DB에 동기화

    선택한 페이지들을 백그라운드에서 가져와서 벡터 DB에 저장합니다.
    즉시 task_id를 반환하며, 진행 상태는 /sync-status/{task_id}로 확인할 수 있습니다.
    """
    try:
        # 페이지 수 검증 (최대 50개)
        if len(request.page_ids) > 50:
            return NotionSyncPagesResponse(
                success=False,
                error="최대 50개 페이지까지만 동기화할 수 있습니다",
            )

        # 동기화 작업 생성
        from app.services.sync_status import SyncStatusStore
        from app.services.notion_sync import sync_notion_pages_to_vector_db

        status_store = SyncStatusStore()
        task_id = status_store.create_task(total=len(request.page_ids))

        # 백그라운드 작업 시작
        background_tasks.add_task(
            sync_notion_pages_to_vector_db,
            task_id,
            request.access_token,
            request.page_ids,
        )

        return NotionSyncPagesResponse(
            success=True,
            task_id=task_id,
        )

    except Exception as e:
        return NotionSyncPagesResponse(
            success=False,
            error=str(e),
        )


@router.post("/sync-all-pages", response_model=NotionSyncPagesResponse)
async def sync_all_notion_pages(
    request: NotionSyncAllPagesRequest,
    background_tasks: BackgroundTasks,
) -> NotionSyncPagesResponse:
    """모든 노션 페이지를 백그라운드에서 벡터 DB에 동기화

    access_token만으로 모든 페이지를 가져와서 벡터 DB에 저장합니다.
    온보딩 시 "전체 페이지 불러오기"에 사용됩니다.
    즉시 task_id를 반환하며, 진행 상태는 /sync-status/{task_id}로 확인할 수 있습니다.
    """
    try:
        from app.services.sync_status import SyncStatusStore
        from app.services.notion_sync import sync_all_notion_pages_to_vector_db

        # 초기 task 생성 (total은 나중에 업데이트됨)
        status_store = SyncStatusStore()
        task_id = status_store.create_task(total=0)

        # 백그라운드 작업 시작
        background_tasks.add_task(
            sync_all_notion_pages_to_vector_db,
            task_id,
            request.access_token,
        )

        return NotionSyncPagesResponse(
            success=True,
            task_id=task_id,
        )

    except Exception as e:
        return NotionSyncPagesResponse(
            success=False,
            error=str(e),
        )


@router.get("/sync-status/{task_id}", response_model=NotionSyncStatusResponse)
async def get_sync_status(task_id: str) -> NotionSyncStatusResponse:
    """동기화 작업 진행 상태 조회

    task_id를 사용하여 동기화 작업의 현재 상태를 확인합니다.
    """
    try:
        from app.services.sync_status import SyncStatusStore

        status_store = SyncStatusStore()
        task = status_store.get_task(task_id)

        if not task:
            return NotionSyncStatusResponse(
                success=False,
                error="Task not found",
            )

        return NotionSyncStatusResponse(
            success=True,
            status=task.status,
            progress=task.progress,
            total=task.total,
            error=task.error,
        )

    except Exception as e:
        return NotionSyncStatusResponse(
            success=False,
            error=str(e),
        )
