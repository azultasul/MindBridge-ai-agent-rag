"""Notion Sync - 노션 페이지 백그라운드 동기화

노션 페이지를 가져와서 벡터 DB에 저장하는 백그라운드 작업을 처리합니다.
"""

import logging
from typing import List

from app.services.sync_status import SyncStatusStore
from app.services.notion import fetch_page_content_by_id, fetch_pages_metadata_only
from app.agents.agent_librarian.tools import notion2db


logger = logging.getLogger(__name__)


MAX_SYNC_PAGES = 50  # 최대 동기화 페이지 수


async def sync_all_notion_pages_to_vector_db(
    task_id: str,
    access_token: str,
) -> None:
    """
    모든 노션 페이지를 백그라운드에서 벡터 DB에 동기화

    1. 모든 페이지 메타데이터를 가져옴 (최대 20개)
    2. 각 페이지 콘텐츠를 가져옴
    3. 벡터 DB에 저장

    Args:
        task_id: 작업 ID (SyncStatusStore에서 생성)
        access_token: 노션 access token
    """
    status_store = SyncStatusStore()

    logger.info(f"[Sync {task_id}] Starting sync for all pages (max {MAX_SYNC_PAGES})")

    try:
        # 1. 모든 페이지 메타데이터 가져오기
        logger.info(f"[Sync {task_id}] Fetching all pages metadata")
        pages_metadata = await fetch_pages_metadata_only(
            access_token=access_token,
            query="",
            page_size=100,
        )

        if not pages_metadata:
            logger.warning(f"[Sync {task_id}] No pages found")
            status_store.set_failed(task_id, "페이지를 찾을 수 없습니다")
            return

        # 최대 20개로 제한
        if len(pages_metadata) > MAX_SYNC_PAGES:
            logger.info(
                f"[Sync {task_id}] Found {len(pages_metadata)} pages, "
                f"limiting to {MAX_SYNC_PAGES}"
            )
            pages_metadata = pages_metadata[:MAX_SYNC_PAGES]

        # total 업데이트
        total_pages = len(pages_metadata)
        status_store.set_total(task_id, total_pages)
        status_store.update_progress(task_id, 0)

        logger.info(f"[Sync {task_id}] Found {total_pages} pages, starting sync")

        # 2. 각 페이지 콘텐츠 가져오기
        pages = []
        for i, page_meta in enumerate(pages_metadata):
            try:
                logger.info(f"[Sync {task_id}] Fetching page {i+1}/{total_pages}: {page_meta.id}")

                page = await fetch_page_content_by_id(
                    access_token=access_token,
                    page_id=page_meta.id,
                )

                # notion2db에 필요한 형식으로 변환
                pages.append({
                    "title": page.title,
                    "url": page.url,
                    "content": page.content,
                    "content_blocks": [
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
                })

                # 진행률 업데이트
                status_store.update_progress(task_id, i + 1)

                logger.info(f"[Sync {task_id}] Successfully fetched page {page_meta.id}")

            except Exception as e:
                logger.error(f"[Sync {task_id}] Failed to fetch page {page_meta.id}: {e}")
                continue

        logger.info(f"[Sync {task_id}] Fetched {len(pages)}/{total_pages} pages successfully")

        # 3. 벡터 DB에 저장
        if len(pages) == 0:
            logger.warning(f"[Sync {task_id}] No pages to save to vector DB")
            status_store.set_failed(task_id, "모든 페이지 가져오기 실패")
            return

        logger.info(f"[Sync {task_id}] Saving {len(pages)} pages to vector DB")

        result = notion2db(pages)

        if result["success"]:
            print(
                f"[Notion → 벡터 DB] 저장 완료: "
                f"{result['docs_stored']}개 문서, {result['chunks_stored']}개 청크"
            )
            logger.info(
                f"[Sync {task_id}] Successfully saved to vector DB: "
                f"{result['docs_stored']} docs, {result['chunks_stored']} chunks"
            )
            status_store.set_completed(task_id)
        else:
            error_msg = result.get("error", "Unknown error")
            logger.error(f"[Sync {task_id}] Failed to save to vector DB: {error_msg}")
            status_store.set_failed(task_id, error_msg)

    except Exception as e:
        logger.error(f"[Sync {task_id}] Exception during sync: {e}")
        status_store.set_failed(task_id, str(e))


async def sync_notion_pages_to_vector_db(
    task_id: str,
    access_token: str,
    page_ids: List[str],
) -> None:
    """
    백그라운드에서 노션 페이지를 벡터 DB에 동기화

    각 페이지를 순차적으로 가져오고, 진행률을 업데이트하며,
    모든 페이지를 벡터 DB에 저장합니다.

    Args:
        task_id: 작업 ID (SyncStatusStore에서 생성)
        access_token: 노션 access token
        page_ids: 동기화할 페이지 ID 목록
    """
    status_store = SyncStatusStore()

    # 초기 상태: processing 시작
    status_store.update_progress(task_id, 0)

    logger.info(f"[Sync {task_id}] Starting sync for {len(page_ids)} pages")

    pages = []

    # 1. 각 페이지 콘텐츠 가져오기
    for i, page_id in enumerate(page_ids):
        try:
            logger.info(f"[Sync {task_id}] Fetching page {i+1}/{len(page_ids)}: {page_id}")

            page = await fetch_page_content_by_id(
                access_token=access_token,
                page_id=page_id,
            )

            # notion2db에 필요한 형식으로 변환
            pages.append({
                "title": page.title,
                "url": page.url,
                "content": page.content,
                "content_blocks": [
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
            })

            # 진행률 업데이트 (각 페이지 fetch 후)
            status_store.update_progress(task_id, i + 1)

            logger.info(f"[Sync {task_id}] Successfully fetched page {page_id}")

        except Exception as e:
            # 개별 페이지 실패는 로그만 남기고 계속 진행
            logger.error(f"[Sync {task_id}] Failed to fetch page {page_id}: {e}")
            continue

    logger.info(f"[Sync {task_id}] Fetched {len(pages)}/{len(page_ids)} pages successfully")

    # 2. 벡터 DB에 저장
    if len(pages) == 0:
        logger.warning(f"[Sync {task_id}] No pages to save to vector DB")
        status_store.set_failed(task_id, "모든 페이지 가져오기 실패")
        return

    try:
        logger.info(f"[Sync {task_id}] Saving {len(pages)} pages to vector DB")

        result = notion2db(pages)

        if result["success"]:
            print(
                f"[Notion → 벡터 DB] 저장 완료: "
                f"{result['docs_stored']}개 문서, {result['chunks_stored']}개 청크"
            )
            logger.info(
                f"[Sync {task_id}] Successfully saved to vector DB: "
                f"{result['docs_stored']} docs, {result['chunks_stored']} chunks"
            )
            status_store.set_completed(task_id)
        else:
            error_msg = result.get("error", "Unknown error")
            logger.error(f"[Sync {task_id}] Failed to save to vector DB: {error_msg}")
            status_store.set_failed(task_id, error_msg)

    except Exception as e:
        logger.error(f"[Sync {task_id}] Exception during vector DB save: {e}")
        status_store.set_failed(task_id, str(e))
