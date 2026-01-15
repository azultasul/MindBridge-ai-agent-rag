"""벡터 DB 청크 상세 확인 스크립트

저장된 청크들의 내용을 확인합니다.
실행: cd server && uv run python test_chunks_inspect.py
"""

from app.services.vector_store import VectorStore


def inspect_chunks():
    print("=" * 70)
    print("벡터 DB 청크 상세 확인")
    print("=" * 70)

    store = VectorStore()
    stats = store.get_stats()

    print(f"\n[요약]")
    print(f"  - 영상 청크: {stats['video_chunks_count']}개")
    print(f"  - 노션 청크: {stats['notion_chunks_count']}개")

    # ========================================
    # 노션 청크 확인
    # ========================================
    print("\n" + "=" * 70)
    print("노션 청크 상세")
    print("=" * 70)

    notion_collection = store.notion_collection
    all_notion = notion_collection.get(
        include=["documents", "metadatas", "embeddings"]
    )

    # 페이지별로 그룹화
    pages = {}
    for i, (doc_id, doc, metadata) in enumerate(zip(
        all_notion.get("ids", []),
        all_notion.get("documents", []),
        all_notion.get("metadatas", [])
    )):
        ndoc_id = metadata.get("ndoc_id", "unknown")
        title = metadata.get("ndoc_title", "제목 없음")

        if ndoc_id not in pages:
            pages[ndoc_id] = {
                "title": title,
                "chunks": []
            }

        pages[ndoc_id]["chunks"].append({
            "id": doc_id,
            "content": doc,
            "metadata": metadata
        })

    # 페이지별로 출력
    for page_idx, (ndoc_id, page_data) in enumerate(pages.items(), 1):
        title = page_data["title"]
        chunks = page_data["chunks"]

        print(f"\n[{page_idx}] {title}")
        print(f"    ndoc_id: {ndoc_id}")
        print(f"    청크 수: {len(chunks)}개")
        print("-" * 60)

        for chunk_idx, chunk in enumerate(chunks, 1):
            content = chunk["content"]
            # 내용 미리보기 (200자)
            preview = content[:200].replace("\n", " ")
            if len(content) > 200:
                preview += "..."

            print(f"    [{chunk_idx}] ({len(content)}자)")
            print(f"        {preview}")
            print()

    # ========================================
    # 영상 청크 확인
    # ========================================
    print("\n" + "=" * 70)
    print("영상 청크 상세")
    print("=" * 70)

    video_collection = store.video_collection
    all_video = video_collection.get(
        include=["documents", "metadatas"]
    )

    # 영상별로 그룹화
    videos = {}
    for i, (doc_id, doc, metadata) in enumerate(zip(
        all_video.get("ids", []),
        all_video.get("documents", []),
        all_video.get("metadatas", [])
    )):
        video_id = metadata.get("video_id", "unknown")
        title = metadata.get("video_title", "제목 없음")

        if video_id not in videos:
            videos[video_id] = {
                "title": title,
                "chunks": []
            }

        videos[video_id]["chunks"].append({
            "id": doc_id,
            "content": doc,
            "metadata": metadata
        })

    # 영상별로 출력
    for video_idx, (video_id, video_data) in enumerate(videos.items(), 1):
        title = video_data["title"]
        chunks = video_data["chunks"]

        print(f"\n[{video_idx}] {title}")
        print(f"    video_id: {video_id}")
        print(f"    청크 수: {len(chunks)}개")
        print("-" * 60)

        for chunk_idx, chunk in enumerate(chunks[:5], 1):  # 처음 5개만
            content = chunk["content"]
            metadata = chunk["metadata"]
            timestamp = metadata.get("formatted_timestamp", "00:00")

            # 내용 미리보기 (150자)
            preview = content[:150].replace("\n", " ")
            if len(content) > 150:
                preview += "..."

            print(f"    [{chunk_idx}] [{timestamp}] ({len(content)}자)")
            print(f"        {preview}")
            print()

        if len(chunks) > 5:
            print(f"    ... 외 {len(chunks) - 5}개 청크")

    print("\n" + "=" * 70)


def inspect_single_page(page_title_keyword: str):
    """특정 페이지의 청크만 상세 확인"""
    print(f"\n'{page_title_keyword}' 포함 페이지 청크 상세")
    print("=" * 70)

    store = VectorStore()
    notion_collection = store.notion_collection
    all_notion = notion_collection.get(
        include=["documents", "metadatas"]
    )

    for i, (doc_id, doc, metadata) in enumerate(zip(
        all_notion.get("ids", []),
        all_notion.get("documents", []),
        all_notion.get("metadatas", [])
    )):
        title = metadata.get("ndoc_title", "")
        if page_title_keyword.lower() in title.lower():
            print(f"\n[청크 {i+1}] {title}")
            print(f"ID: {doc_id}")
            print(f"길이: {len(doc)}자")
            print("-" * 50)
            print(doc)
            print("-" * 50)


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        # 특정 페이지 검색
        keyword = " ".join(sys.argv[1:])
        inspect_single_page(keyword)
    else:
        # 전체 확인
        inspect_chunks()
