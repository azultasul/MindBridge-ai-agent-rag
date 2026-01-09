"""
Notion Service - Notion API 연동
"""

from typing import List, Dict, Any, Optional
from notion_client import Client
from tenacity import retry, wait_exponential, stop_after_attempt


class NotionService:
    """
    Notion API 서비스

    사용자의 Notion 워크스페이스에서 문서를 검색하고 내용을 가져옵니다.
    """

    def __init__(self, access_token: str):
        """
        Notion 서비스 초기화

        Args:
            access_token: Notion OAuth 액세스 토큰
        """
        self.client = Client(auth=access_token)
        self._user_id = None

    @property
    def user_id(self) -> str:
        """사용자 ID (workspace_id로 대체)"""
        if self._user_id is None:
            # 봇 정보에서 workspace_id 가져오기
            me = self.client.users.me()
            self._user_id = me.get("bot", {}).get("workspace_name", "default")
        return self._user_id

    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(3)
    )
    def search_by_keywords(
        self,
        keywords: List[str],
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        키워드로 Notion 문서 검색

        Args:
            keywords: 검색 키워드 리스트
            max_results: 최대 결과 수

        Returns:
            검색된 문서 리스트
        """
        documents = []
        seen_ids = set()

        # 각 키워드로 검색
        for keyword in keywords:
            if len(documents) >= max_results:
                break

            results = self.client.search(
                query=keyword,
                filter={"property": "object", "value": "page"},
                page_size=min(max_results - len(documents), 10)
            )

            for page in results.get("results", []):
                page_id = page["id"]

                # 중복 제거
                if page_id in seen_ids:
                    continue
                seen_ids.add(page_id)

                # 문서 정보 추출
                doc = self._extract_page_info(page)
                if doc:
                    documents.append(doc)

                if len(documents) >= max_results:
                    break

        return documents

    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(3)
    )
    def search_in_database(
        self,
        database_id: str,
        keywords: List[str],
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        특정 데이터베이스에서 키워드로 검색

        Args:
            database_id: Notion 데이터베이스 ID
            keywords: 검색 키워드 리스트
            max_results: 최대 결과 수

        Returns:
            검색된 문서 리스트
        """
        documents = []

        # 데이터베이스 쿼리 (모든 페이지 가져오기)
        # Notion API는 데이터베이스 내 텍스트 검색을 직접 지원하지 않음
        # 따라서 전체 페이지를 가져와서 클라이언트에서 필터링
        results = self.client.databases.query(
            database_id=database_id,
            page_size=100
        )

        for page in results.get("results", []):
            doc = self._extract_page_info(page)
            if doc:
                # 키워드 매칭 확인 (제목 또는 태그에 포함)
                title_lower = doc["title"].lower()
                tags_lower = [t.lower() for t in doc.get("tags", [])]

                for keyword in keywords:
                    kw_lower = keyword.lower()
                    if kw_lower in title_lower or any(kw_lower in tag for tag in tags_lower):
                        documents.append(doc)
                        break

            if len(documents) >= max_results:
                break

        return documents

    def _extract_page_info(self, page: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Notion 페이지에서 필요한 정보 추출

        Args:
            page: Notion API 페이지 객체

        Returns:
            추출된 문서 정보 또는 None
        """
        try:
            page_id = page["id"]
            url = page.get("url", f"https://notion.so/{page_id.replace('-', '')}")

            # 제목 추출
            title = self._extract_title(page)
            if not title:
                return None

            # 태그 추출 (multi_select 속성에서)
            tags = self._extract_tags(page)

            return {
                "id": page_id,
                "title": title,
                "url": url,
                "tags": tags,
                "content": ""  # 나중에 get_page_content로 채움
            }
        except Exception:
            return None

    def _extract_title(self, page: Dict[str, Any]) -> str:
        """페이지 제목 추출"""
        properties = page.get("properties", {})

        # Title 속성 찾기
        for prop_name, prop_value in properties.items():
            if prop_value.get("type") == "title":
                title_array = prop_value.get("title", [])
                if title_array:
                    return "".join(t.get("plain_text", "") for t in title_array)

        # Name 속성 시도
        if "Name" in properties:
            name_prop = properties["Name"]
            if name_prop.get("type") == "title":
                title_array = name_prop.get("title", [])
                if title_array:
                    return "".join(t.get("plain_text", "") for t in title_array)

        return ""

    def _extract_tags(self, page: Dict[str, Any]) -> List[str]:
        """페이지 태그 추출 (multi_select 또는 select 속성에서)"""
        tags = []
        properties = page.get("properties", {})

        for prop_name, prop_value in properties.items():
            prop_type = prop_value.get("type")

            if prop_type == "multi_select":
                for option in prop_value.get("multi_select", []):
                    tags.append(option.get("name", ""))

            elif prop_type == "select":
                select_value = prop_value.get("select")
                if select_value:
                    tags.append(select_value.get("name", ""))

        return [t for t in tags if t]  # 빈 문자열 제거

    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(3)
    )
    def get_page_content(
        self,
        page_id: str,
        max_blocks: int = 100
    ) -> str:
        """
        페이지 본문 내용 가져오기

        Args:
            page_id: Notion 페이지 ID
            max_blocks: 최대 블록 수

        Returns:
            페이지 본문 텍스트
        """
        content_parts = []

        try:
            # 블록 조회
            blocks = self.client.blocks.children.list(
                block_id=page_id,
                page_size=max_blocks
            )

            for block in blocks.get("results", []):
                text = self._extract_block_text(block)
                if text:
                    content_parts.append(text)

        except Exception:
            pass

        return "\n".join(content_parts)

    def _extract_block_text(self, block: Dict[str, Any]) -> str:
        """블록에서 텍스트 추출"""
        block_type = block.get("type")

        if not block_type:
            return ""

        block_content = block.get(block_type, {})

        # rich_text를 포함하는 블록 타입들
        rich_text_types = [
            "paragraph", "heading_1", "heading_2", "heading_3",
            "bulleted_list_item", "numbered_list_item",
            "quote", "callout", "toggle"
        ]

        if block_type in rich_text_types:
            rich_text = block_content.get("rich_text", [])
            return "".join(rt.get("plain_text", "") for rt in rich_text)

        elif block_type == "code":
            rich_text = block_content.get("rich_text", [])
            return "".join(rt.get("plain_text", "") for rt in rich_text)

        elif block_type == "to_do":
            rich_text = block_content.get("rich_text", [])
            checked = block_content.get("checked", False)
            text = "".join(rt.get("plain_text", "") for rt in rich_text)
            return f"[{'x' if checked else ' '}] {text}"

        return ""

    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(3)
    )
    def get_documents_with_content(
        self,
        keywords: List[str],
        max_results: int = 10,
        database_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        키워드로 문서를 검색하고 본문 내용까지 가져오기

        Args:
            keywords: 검색 키워드 리스트
            max_results: 최대 결과 수
            database_id: 특정 데이터베이스 ID (선택)

        Returns:
            본문이 포함된 문서 리스트
        """
        # 키워드로 문서 검색
        if database_id:
            documents = self.search_in_database(database_id, keywords, max_results)
        else:
            documents = self.search_by_keywords(keywords, max_results)

        # 각 문서의 본문 가져오기
        for doc in documents:
            content = self.get_page_content(doc["id"])
            doc["content"] = content

        return documents

    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(3)
    )
    def get_database_schema(self, database_id: str) -> Dict[str, Any]:
        """
        데이터베이스 스키마 조회

        Args:
            database_id: Notion 데이터베이스 ID

        Returns:
            데이터베이스 속성 스키마
        """
        db = self.client.databases.retrieve(database_id=database_id)
        return db.get("properties", {})

    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(3)
    )
    def list_databases(self) -> List[Dict[str, Any]]:
        """
        사용자의 데이터베이스 목록 조회

        Returns:
            데이터베이스 리스트 [{"id": ..., "title": ...}]
        """
        databases = []

        results = self.client.search(
            filter={"property": "object", "value": "database"},
            page_size=100
        )

        for db in results.get("results", []):
            db_id = db["id"]

            # 제목 추출
            title_array = db.get("title", [])
            title = "".join(t.get("plain_text", "") for t in title_array)

            if title:
                databases.append({
                    "id": db_id,
                    "title": title
                })

        return databases
