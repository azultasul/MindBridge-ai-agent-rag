"""
API 통합 테스트 - content_blocks 기능 확인
"""
import json
import sys

import httpx


def test_api_schema():
    """API 스키마 확인 - content_blocks 포함 여부"""
    print("=" * 60)
    print("API 스키마 테스트")
    print("=" * 60)
    print()

    try:
        # OpenAPI 스키마 가져오기
        response = httpx.get("http://127.0.0.1:8000/openapi.json", timeout=5.0)
        response.raise_for_status()
        schema = response.json()

        print("[1/3] OpenAPI 스키마 가져오기... [OK]")

        # ContentBlock 스키마 확인
        if "ContentBlock" in schema.get("components", {}).get("schemas", {}):
            content_block_schema = schema["components"]["schemas"]["ContentBlock"]
            print("[2/3] ContentBlock 스키마 존재 확인... [OK]")
            print(f"  - Properties: {list(content_block_schema.get('properties', {}).keys())}")

            required_fields = ["block_id", "section", "type", "text", "depth", "url"]
            actual_fields = list(content_block_schema.get("properties", {}).keys())

            missing = set(required_fields) - set(actual_fields)
            if missing:
                print(f"  [WARN] 누락된 필드: {missing}")
            else:
                print(f"  [OK] 모든 필수 필드 존재")
        else:
            print("[2/3] ContentBlock 스키마 존재 확인... [FAIL]")
            return False

        # NotionPageInfo에 content_blocks 포함 확인
        if "NotionPageInfo" in schema.get("components", {}).get("schemas", {}):
            page_info_schema = schema["components"]["schemas"]["NotionPageInfo"]
            properties = page_info_schema.get("properties", {})

            if "content_blocks" in properties:
                print("[3/3] NotionPageInfo.content_blocks 필드 확인... [OK]")
                content_blocks_def = properties["content_blocks"]
                print(f"  - Type: {content_blocks_def.get('type', 'unknown')}")
                print(f"  - Items: {content_blocks_def.get('items', {}).get('$ref', 'unknown')}")
            else:
                print("[3/3] NotionPageInfo.content_blocks 필드 확인... [FAIL]")
                print(f"  - Available fields: {list(properties.keys())}")
                return False
        else:
            print("[3/3] NotionPageInfo 스키마 존재 확인... [FAIL]")
            return False

        print()
        print("[OK] API 스키마 테스트 통과")
        return True

    except httpx.ConnectError:
        print("[ERROR] 서버에 연결할 수 없습니다. 서버가 실행 중인지 확인하세요.")
        print("  실행 명령: cd server && uv run uvicorn app.main:app --reload")
        return False
    except Exception as e:
        print(f"[ERROR] 예상치 못한 오류: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_api_endpoints():
    """API 엔드포인트 존재 확인"""
    print()
    print("=" * 60)
    print("API 엔드포인트 테스트")
    print("=" * 60)
    print()

    try:
        # OpenAPI 스키마에서 엔드포인트 확인
        response = httpx.get("http://127.0.0.1:8000/openapi.json", timeout=5.0)
        response.raise_for_status()
        schema = response.json()

        paths = schema.get("paths", {})
        notion_endpoints = [
            path for path in paths.keys() if path.startswith("/api/v1/notion")
        ]

        print(f"[OK] Notion API 엔드포인트 {len(notion_endpoints)}개 발견:")
        for endpoint in sorted(notion_endpoints):
            methods = list(paths[endpoint].keys())
            print(f"  - {endpoint}: {methods}")

        # 필수 엔드포인트 확인
        required_endpoints = [
            "/api/v1/notion/search/metadata",
            "/api/v1/notion/pages/content",
        ]

        missing = set(required_endpoints) - set(notion_endpoints)
        if missing:
            print()
            print(f"[WARN] 누락된 엔드포인트: {missing}")
            return False
        else:
            print()
            print("[OK] 모든 필수 엔드포인트 존재")
            return True

    except Exception as e:
        print(f"[ERROR] {e}")
        return False


def test_mock_response_structure():
    """Mock 데이터로 응답 구조 테스트"""
    print()
    print("=" * 60)
    print("응답 구조 테스트 (Mock 데이터)")
    print("=" * 60)
    print()

    from app.api.schemas.notion import ContentBlock, NotionPageInfo

    # Mock 데이터 생성
    try:
        content_block = ContentBlock(
            block_id="test-block-123",
            section="Test Section",
            type="paragraph",
            text="This is a test paragraph.",
            depth=0,
            url="https://notion.so/page#testblock123",
        )

        page_info = NotionPageInfo(
            id="page-123",
            title="Test Page",
            url="https://notion.so/page123",
            content="Full content here...",
            content_length=20,
            content_blocks=[content_block],
        )

        # JSON 직렬화 테스트
        page_dict = page_info.model_dump()
        page_json = json.dumps(page_dict, ensure_ascii=False, indent=2)

        print("[1/2] Pydantic 모델 생성... [OK]")
        print("[2/2] JSON 직렬화... [OK]")
        print()
        print("응답 구조 샘플:")
        print("-" * 60)
        print(page_json)
        print("-" * 60)
        print()
        print("[OK] 응답 구조 테스트 통과")
        return True

    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """모든 통합 테스트 실행"""
    print()
    print("*" * 60)
    print("Notion Content Blocks API 통합 테스트")
    print("*" * 60)
    print()

    results = []

    # 1. API 스키마 테스트
    results.append(("API 스키마", test_api_schema()))

    # 2. API 엔드포인트 테스트
    results.append(("API 엔드포인트", test_api_endpoints()))

    # 3. 응답 구조 테스트
    results.append(("응답 구조", test_mock_response_structure()))

    # 결과 요약
    print()
    print("=" * 60)
    print("테스트 결과 요약")
    print("=" * 60)
    for name, result in results:
        status = "[OK]" if result else "[FAIL]"
        print(f"  {status} {name}")

    all_passed = all(result for _, result in results)
    print()
    if all_passed:
        print("[SUCCESS] 모든 통합 테스트 통과!")
        return 0
    else:
        print("[FAIL] 일부 테스트 실패")
        return 1


if __name__ == "__main__":
    sys.exit(main())
