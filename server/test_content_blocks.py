"""
Notion content_blocks 기능 테스트
"""
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.notion import (
    ContentBlock,
    NotionPage,
    get_blocks_recursive,
    get_page_with_content,
)


def test_content_block_creation():
    """ContentBlock dataclass 생성 테스트"""
    block = ContentBlock(
        block_id="test123",
        section="Test Section",
        type="paragraph",
        text="Test text content",
        depth=0,
        url="https://notion.so/page#test123",
    )

    assert block.block_id == "test123"
    assert block.section == "Test Section"
    assert block.type == "paragraph"
    assert block.text == "Test text content"
    assert block.depth == 0
    assert block.url == "https://notion.so/page#test123"
    print("[OK] ContentBlock 생성 테스트 통과")


def test_notion_page_with_blocks():
    """NotionPage에 content_blocks 포함 테스트"""
    blocks = [
        ContentBlock(
            block_id="block1",
            section="Section 1",
            type="paragraph",
            text="First paragraph",
            depth=0,
            url="https://notion.so/page#block1",
        ),
        ContentBlock(
            block_id="block2",
            section="Section 1",
            type="paragraph",
            text="Second paragraph",
            depth=0,
            url="https://notion.so/page#block2",
        ),
    ]

    page = NotionPage(
        id="page123",
        title="Test Page",
        url="https://notion.so/page123",
        content="First paragraph\nSecond paragraph",
        content_blocks=blocks,
    )

    assert page.id == "page123"
    assert page.title == "Test Page"
    assert len(page.content_blocks) == 2
    assert page.content_blocks[0].section == "Section 1"
    assert page.content_blocks[1].text == "Second paragraph"
    print("[OK] NotionPage with content_blocks 테스트 통과")


async def test_get_blocks_recursive_with_sections():
    """get_blocks_recursive 함수 섹션 추적 테스트"""

    # Mock Notion API 응답
    mock_response_data = {
        "results": [
            {
                "id": "heading-id-1",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [{"plain_text": "Introduction"}]
                },
                "has_children": False,
            },
            {
                "id": "para-id-1",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"plain_text": "This is the first paragraph."}]
                },
                "has_children": False,
            },
            {
                "id": "heading-id-2",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [{"plain_text": "Main Content"}]
                },
                "has_children": False,
            },
            {
                "id": "para-id-2",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"plain_text": "This is the second paragraph."}]
                },
                "has_children": False,
            },
        ],
        "has_more": False,
    }

    # Mock httpx.AsyncClient
    with patch("httpx.AsyncClient") as mock_client:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data

        mock_client_instance = AsyncMock()
        mock_client_instance.get.return_value = mock_response
        mock_client.return_value.__aenter__.return_value = mock_client_instance

        # 함수 호출
        text_list, blocks_list = await get_blocks_recursive(
            access_token="test_token",
            block_id="page123",
            page_url="https://notion.so/page123",
            depth=0,
            max_depth=5,
        )

        # 검증
        assert len(blocks_list) == 4, f"Expected 4 blocks, got {len(blocks_list)}"

        # 첫 번째 헤딩
        assert blocks_list[0].type == "heading_2"
        assert blocks_list[0].text == "Introduction"
        assert blocks_list[0].section == "Introduction"

        # 첫 번째 단락 (Introduction 섹션에 속함)
        assert blocks_list[1].type == "paragraph"
        assert blocks_list[1].text == "This is the first paragraph."
        assert blocks_list[1].section == "Introduction"

        # 두 번째 헤딩
        assert blocks_list[2].type == "heading_2"
        assert blocks_list[2].text == "Main Content"
        assert blocks_list[2].section == "Main Content"

        # 두 번째 단락 (Main Content 섹션에 속함)
        assert blocks_list[3].type == "paragraph"
        assert blocks_list[3].text == "This is the second paragraph."
        assert blocks_list[3].section == "Main Content"

        # URL 형식 확인
        assert blocks_list[0].url == "https://notion.so/page123#headingid1"
        assert blocks_list[1].url == "https://notion.so/page123#paraid1"

        print("[OK] get_blocks_recursive 섹션 추적 테스트 통과")


async def test_chatbot_prompt_with_content_blocks():
    """챗봇 프롬프트 생성 테스트"""
    from app.agents.chatbot.graph import build_system_message

    state = {
        "video_title": "React Hooks Tutorial",
        "video_channel": "Tech Channel",
        "video_summary": "Learn React Hooks",
        "transcript": "[00:00] Introduction to React Hooks",
        "related_docs": [
            {
                "title": "React Study Notes",
                "url": "https://notion.so/react-notes",
                "content": "Full content here...",
                "content_blocks": [
                    {
                        "block_id": "block1",
                        "section": "Hooks Basics",
                        "type": "paragraph",
                        "text": "useState is a Hook that lets you add state to function components.",
                        "depth": 0,
                        "url": "https://notion.so/react-notes#block1",
                    },
                    {
                        "block_id": "block2",
                        "section": "Hooks Basics",
                        "type": "paragraph",
                        "text": "useEffect is a Hook for side effects.",
                        "depth": 0,
                        "url": "https://notion.so/react-notes#block2",
                    },
                    {
                        "block_id": "block3",
                        "section": "Advanced Patterns",
                        "type": "paragraph",
                        "text": "Custom hooks let you reuse stateful logic.",
                        "depth": 0,
                        "url": "https://notion.so/react-notes#block3",
                    },
                ],
            }
        ],
        "messages": [],
    }

    message = build_system_message(state)

    # 검증
    assert "React Study Notes" in message
    assert "Hooks Basics" in message
    assert "Advanced Patterns" in message
    assert "useState is a Hook" in message
    assert "출처:" in message or "(출처:" in message
    assert "https://notion.so/react-notes#block1" in message

    print("[OK] 챗봇 프롬프트 생성 테스트 통과")
    print(f"  - 프롬프트 길이: {len(message)} characters")
    print(f"  - 섹션 포함 여부: {'Hooks Basics' in message}")
    print(f"  - URL 포함 여부: {'https://notion.so/react-notes#block1' in message}")


def run_tests():
    """모든 테스트 실행"""
    print("=" * 60)
    print("Notion Content Blocks 기능 테스트 시작")
    print("=" * 60)
    print()

    # 동기 테스트
    print("[1/4] ContentBlock 생성 테스트...")
    test_content_block_creation()
    print()

    print("[2/4] NotionPage with content_blocks 테스트...")
    test_notion_page_with_blocks()
    print()

    # 비동기 테스트
    print("[3/4] get_blocks_recursive 섹션 추적 테스트...")
    asyncio.run(test_get_blocks_recursive_with_sections())
    print()

    print("[4/4] 챗봇 프롬프트 생성 테스트...")
    asyncio.run(test_chatbot_prompt_with_content_blocks())
    print()

    print("=" * 60)
    print("모든 테스트 통과!")
    print("=" * 60)


if __name__ == "__main__":
    run_tests()
