"""
Agent Librarian Tools - 벡터 DB 서비스 레이어

제공 기능:
1. video2db - 영상 분석 결과 저장
2. notion2db - 노션 문서 저장 (청크 분할)
3. recommend_docs_3 - 관련 문서 Top 3 추천
4. search_contexts - 채팅용 컨텍스트 검색
"""

import re
import textwrap
from typing import List, Dict, Any
from collections import defaultdict

from .services.vector_store import VectorStore
from .services.rag import RAG


# ============================================================
# 싱글톤 서비스 인스턴스
# ============================================================

_vector_store = None
_rag = None


def get_vector_store() -> VectorStore:
    """벡터 저장소 싱글톤"""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store


def get_rag() -> RAG:
    """RAG 검색 파이프라인 싱글톤"""
    global _rag
    if _rag is None:
        _rag = RAG(get_vector_store())
    return _rag


# ============================================================
# [1] 영상 분석 결과 저장
# ============================================================

def video2db(video_analysis_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    영상 분석 API 응답을 벡터 DB에 저장

    Args:
        video_analysis_result: 영상 분석 API 응답
            {
                "success": true,
                "metadata": {"video_id": ..., "title": ...},
                "keywords": [...],
                "transcript_chunks": [{"start": ..., "end": ..., "text": ...}]
            }

    Returns:
        {"success": bool, "chunks_stored": int, "error": str | None}
    """
    try:
        if not video_analysis_result.get("success"):
            return {
                "success": False,
                "chunks_stored": 0,
                "error": "영상 분석 결과가 유효하지 않습니다"
            }

        metadata = video_analysis_result.get("metadata", {})
        keywords = video_analysis_result.get("keywords", [])
        transcript_chunks = video_analysis_result.get("transcript_chunks", [])

        video_id = metadata.get("video_id", "")
        video_title = metadata.get("title", "")

        if not video_id or not transcript_chunks:
            return {
                "success": False,
                "chunks_stored": 0,
                "error": "video_id 또는 transcript_chunks가 없습니다"
            }

        # 서비스 인스턴스
        chroma = get_vector_store()

        # 벡터 DB에 저장 (내부에서 임베딩 처리)
        stored_count = chroma.add_video_chunks(
            video_id=video_id,
            video_title=video_title,
            keywords=keywords,
            chunks=transcript_chunks,
        )

        return {
            "success": True,
            "chunks_stored": stored_count,
            "error": None
        }

    except Exception as e:
        return {
            "success": False,
            "chunks_stored": 0,
            "error": str(e)
        }


# ============================================================
# [2] 노션 문서 저장 (청크 분할)
# ============================================================

def split_markdown(md: str, min_len: int = 200, max_len: int = 900) -> List[str]:
    """
    마크다운 텍스트를 헤딩 기준으로 청크 분할

    전략:
    - H1 헤딩에서만 분할 (H2, H3 등은 같은 청크에 포함)
    - 헤딩만 있고 내용 없음 → 다음 청크와 병합
    - 직전 상위 헤딩을 [prefix]로 추가
    - min_len 미만 → 다음 청크와 병합
    - max_len 초과 → 추가 분할
    - 헤딩이 없는 경우 → 전체 텍스트를 max_len 기준으로 분할

    Args:
        md: 마크다운 텍스트
        min_len: 최소 청크 길이 (미만 시 다음 청크와 병합)
        max_len: 최대 청크 길이 (초과 시 추가 분할)

    Returns:
        청크 리스트
    """
    if not md:
        return []

    md = md.strip()
    if not md:
        return []

    lines = md.splitlines()
    raw_chunks = []  # (chunk_text, heading_level, parent_heading)
    heading_stack = {}  # {level: heading_text} - 상위 헤딩 추적

    buf = []  # 현재 청크 버퍼
    buf_heading_level = 0  # 현재 버퍼의 헤딩 레벨

    def get_parent_heading(level: int) -> str:
        """직전 상위 헤딩 텍스트 반환"""
        for l in range(level - 1, 0, -1):
            if l in heading_stack:
                return heading_stack[l]
        return ""

    def has_content(buf_lines: List[str]) -> bool:
        """헤딩 외 실제 내용이 있는지 확인"""
        for line in buf_lines:
            stripped = line.strip()
            if stripped and not re.match(r"^#{1,6}\s", stripped):
                return True
        return False

    def save_buffer():
        """버퍼를 raw_chunks에 저장"""
        nonlocal buf
        if not buf:
            return

        chunk = "\n".join(buf).strip()
        if not chunk:
            buf = []
            return

        # 헤딩만 있고 내용 없으면 저장하지 않음 (단, 버퍼는 비우지 않음)
        if not has_content(buf):
            return

        parent = get_parent_heading(buf_heading_level)
        raw_chunks.append((chunk, buf_heading_level, parent))
        buf = []

    for line in lines:
        heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)

        if heading_match:
            level = len(heading_match.group(1))
            heading_text = heading_match.group(2).strip()

            # H1에서만 새 청크 시작 (H2, H3 등은 같은 청크에 포함)
            if level == 1:
                # 버퍼에 내용이 있으면 먼저 저장
                if has_content(buf):
                    save_buffer()

                # 헤딩 스택 초기화 후 H1 추가
                heading_stack.clear()
                heading_stack[level] = heading_text

                # 새 버퍼 시작
                buf = [line]
                buf_heading_level = level
            else:
                # H2 이하는 버퍼에 추가 (같은 청크에 포함)
                buf.append(line)
                # 헤딩 스택 업데이트 (컨텍스트 추적용)
                heading_stack_new = {l: h for l, h in heading_stack.items() if l < level}
                heading_stack_new[level] = heading_text
                heading_stack.clear()
                heading_stack.update(heading_stack_new)
        else:
            buf.append(line)

    # 마지막 버퍼 저장
    save_buffer()

    # 헤딩 기반 분할이 실패한 경우, 전체 텍스트를 단순 분할
    if not raw_chunks:
        # 빈 줄을 기준으로 단락 분리
        paragraphs = re.split(r'\n\s*\n', md)
        for para in paragraphs:
            para = para.strip()
            if para:
                raw_chunks.append((para, 0, ""))

    # 여전히 청크가 없으면 전체를 하나의 청크로
    if not raw_chunks:
        raw_chunks.append((md, 0, ""))

    # min_len 미만 청크 병합
    merged_chunks = []
    i = 0
    while i < len(raw_chunks):
        chunk_text, level, parent = raw_chunks[i]

        # 현재 청크가 min_len 미만이면 다음 청크와 병합 시도
        while len(chunk_text) < min_len and i + 1 < len(raw_chunks):
            next_text, next_level, next_parent = raw_chunks[i + 1]
            chunk_text = chunk_text + "\n\n" + next_text
            i += 1

        merged_chunks.append((chunk_text, level, parent))
        i += 1

    # prefix 추가 및 max_len 초과 분할
    parts = []
    for chunk_text, level, parent in merged_chunks:
        # prefix 추가
        if parent:
            chunk_text = f"[{parent}] {chunk_text}"

        # max_len 초과 시 분할
        if len(chunk_text) > max_len:
            parts.extend(textwrap.wrap(chunk_text, max_len, break_long_words=False, break_on_hyphens=False))
        else:
            parts.append(chunk_text)

    return [p for p in parts if p.strip()]


def _extract_notion_id(url: str) -> str:
    """노션 URL에서 페이지 ID 추출"""
    if not url:
        return ""
    # https://notion.so/page-id 또는 https://notion.so/workspace/page-id
    parts = url.rstrip("/").split("/")
    if parts:
        # page-id 또는 page-id#block-id 형태
        page_part = parts[-1].split("#")[0].split("?")[0]
        # UUID 형태가 아닌 경우 마지막 32자리 추출 시도
        if len(page_part) >= 32:
            return page_part[-32:]
        return page_part
    return ""


def _format_block_as_markdown(block: Dict[str, Any]) -> str:
    """블록을 마크다운 형식으로 변환"""
    block_type = block.get("type", "")
    text = block.get("text", "")

    if not text and block_type not in ("code", "equation", "table_row"):
        return ""

    # 헤딩
    if block_type == "heading_1":
        return f"# {text}"
    if block_type == "heading_2":
        return f"## {text}"
    if block_type == "heading_3":
        return f"### {text}"

    # 리스트
    if block_type in ("bulleted_list_item", "numbered_list_item", "to_do"):
        depth = block.get("depth", 0)
        indent = "  " * depth
        return f"{indent}- {text}"

    # 인용
    if block_type == "quote":
        return f"> {text}"

    # 코드
    if block_type == "code":
        lang = block.get("language", "")
        return f"```{lang}\n{text}\n```"

    # 콜아웃
    if block_type == "callout":
        return f"💡 {text}"

    # 수식
    if block_type == "equation":
        expression = block.get("expression", text)
        return f"${expression}$"

    # 테이블 행은 _get_content_from_blocks에서 처리
    if block_type == "table_row":
        return None  # 별도 처리 필요

    # 토글, 단락 등 기본
    return text


def _get_content_from_blocks(content_blocks: List[Dict[str, Any]]) -> str:
    """content_blocks에서 마크다운 형식으로 텍스트 추출

    테이블 행은 첫 번째 행을 헤더로 간주하고,
    이후 행은 '컬럼명: 값' 형식으로 변환합니다.
    """
    lines = []
    table_header = None  # 테이블 헤더 (컬럼명 리스트)

    for block in content_blocks:
        block_type = block.get("type", "")

        # 테이블 행 처리
        if block_type == "table_row":
            cells = block.get("cells", [])
            if not cells:
                continue

            if table_header is None:
                # 첫 번째 행 = 헤더
                table_header = cells
            else:
                # 데이터 행 = 컬럼명: 값 형식으로 변환
                pairs = []
                for i, cell in enumerate(cells):
                    if i < len(table_header):
                        col_name = table_header[i]
                        pairs.append(f"{col_name}: {cell}")
                    else:
                        pairs.append(cell)
                if pairs:
                    lines.append(", ".join(pairs))
        else:
            # 테이블이 아닌 블록이 나오면 헤더 초기화
            table_header = None

            formatted = _format_block_as_markdown(block)
            if formatted:
                lines.append(formatted)

    return "\n".join(lines)


def notion2db(notion_docs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    노션 문서를 벡터 DB에 저장

    Args:
        notion_docs: 노션 문서 리스트
            [
                {
                    "title": "페이지 제목",
                    "url": "https://notion.so/page-id",
                    "content": "전체 텍스트 내용...",  # 선택적
                    "content_blocks": [...]  # 선택적
                }
            ]

    Returns:
        {"success": bool, "docs_stored": int, "chunks_stored": int, "error": str | None}
    """
    try:
        if not notion_docs:
            return {
                "success": True,
                "docs_stored": 0,
                "chunks_stored": 0,
                "error": None
            }

        # 서비스 인스턴스
        chroma = get_vector_store()

        docs_stored = 0
        docs_skipped = 0
        total_chunks_stored = 0

        print(f"[notion2db] ========== 노션 문서 저장 시작 (총 {len(notion_docs)}개) ==========")

        for idx, doc in enumerate(notion_docs, 1):
            ndoc_title = doc.get("title", "")
            url = doc.get("url", "")
            ndoc_id = _extract_notion_id(url)

            print(f"[notion2db] [{idx}/{len(notion_docs)}] Processing: '{ndoc_title}'")

            # content_blocks 우선 (마크다운 형식 유지), 없으면 content 사용
            content_blocks = doc.get("content_blocks", [])
            if content_blocks:
                content = _get_content_from_blocks(content_blocks)
                print(f"[notion2db]   - content_blocks에서 추출: {len(content)}자")
            else:
                content = doc.get("content", "")
                print(f"[notion2db]   - content 필드 사용: {len(content)}자")

            if not ndoc_id:
                print(f"[notion2db]   ❌ SKIP: ndoc_id 추출 실패 (url={url})")
                docs_skipped += 1
                continue

            if not content:
                print(f"[notion2db]   ❌ SKIP: content가 비어있음 (blocks={len(content_blocks)}개)")
                docs_skipped += 1
                continue

            # 헤딩 기준 청크 분할
            chunks = split_markdown(content)

            if not chunks:
                print(f"[notion2db]   ❌ SKIP: 청크 분할 실패 (content 길이={len(content)})")
                docs_skipped += 1
                continue

            print(f"[notion2db]   - {len(chunks)}개 청크로 분할됨")

            # 벡터 DB에 저장 (내부에서 임베딩 처리)
            chunks_stored = chroma.add_notion_chunks(
                ndoc_id=ndoc_id,
                ndoc_title=ndoc_title,
                url=url,
                chunks=chunks,
            )

            docs_stored += 1
            total_chunks_stored += chunks_stored
            print(f"[notion2db]   ✅ SAVED: {chunks_stored}개 청크 저장됨 (ndoc_id={ndoc_id[:8]}...)")

        print(f"[notion2db] ========== 완료 ==========")
        print(f"[notion2db] 저장: {docs_stored}개 문서, {total_chunks_stored}개 청크")
        print(f"[notion2db] 스킵: {docs_skipped}개 문서")

        # 저장 후 DB 상태 확인
        stats = chroma.get_stats()
        print(f"[notion2db] 현재 DB 상태: 영상 {stats['video_chunks_count']}개, 노션 {stats['notion_chunks_count']}개 청크")

        return {
            "success": True,
            "docs_stored": docs_stored,
            "chunks_stored": total_chunks_stored,
            "error": None
        }

    except Exception as e:
        print(f"[notion2db] ❌ ERROR: {str(e)}")
        return {
            "success": False,
            "docs_stored": 0,
            "chunks_stored": 0,
            "error": str(e)
        }


# ============================================================
# [3] 관련 문서 추천 (2단계 방식)
# ============================================================

def recommend_docs(
    video_analysis_result: Dict[str, Any],
    top_k: int = 3
) -> Dict[str, Any]:
    """
    영상 기반으로 관련 노션 문서 Top 3 추천

    - 노션 문서가 5개 이하: 전체 문서 반환 (필터링/리랭킹 생략)
    - 노션 문서가 6개 이상: 2단계 방식 적용
        1단계: 키워드 필터링으로 노션 문서 선별
        2단계: 영상 청크와 노션 청크 비교 후 점수 집계

    Args:
        video_analysis_result: 영상 분석 결과
        top_k: 반환할 문서 수

    Returns:
        {
            "success": bool,
            "recommendations": [
                {"ndoc_id": ..., "ndoc_title": ..., "url": ..., "score": ...}
            ],
            "error": str | None
        }
    """
    try:
        if not video_analysis_result.get("success"):
            return {
                "success": False,
                "recommendations": [],
                "error": "영상 분석 결과가 유효하지 않습니다"
            }

        keywords = video_analysis_result.get("keywords", [])
        transcript_chunks = video_analysis_result.get("transcript_chunks", [])

        if not transcript_chunks:
            return {
                "success": False,
                "recommendations": [],
                "error": "transcript_chunks가 없습니다"
            }

        # 서비스 인스턴스
        chroma = get_vector_store()

        # 전체 노션 문서 조회
        all_notion_docs = chroma.get_all_notion_docs()

        if not all_notion_docs:
            return {
                "success": True,
                "recommendations": [],
                "error": None
            }

        # 노션 문서가 5개 이하면 필터링/리랭킹 없이 전체 반환
        if len(all_notion_docs) <= 5:
            recommendations = [
                {
                    "ndoc_id": doc["ndoc_id"],
                    "ndoc_title": doc["ndoc_title"],
                    "url": doc["url"],
                    "score": 1.0
                }
                for doc in all_notion_docs[:top_k]
            ]
            return {
                "success": True,
                "recommendations": recommendations,
                "error": None
            }

        # === 노션 문서가 6개 이상: 2단계 방식 적용 ===

        # 1단계: 키워드 기반 검색으로 후보 문서 선별
        keywords_text = " ".join(keywords)

        notion_results = chroma.search_notion_by_keyword_filter(
            query=keywords_text,
            keywords=keywords,
            top_k=10
        )

        if not notion_results:
            return {
                "success": True,
                "recommendations": [],
                "error": None
            }

        # 후보 문서 ID 추출
        candidate_ndoc_ids = list({
            r.get("metadata", {}).get("ndoc_id")
            for r in notion_results
            if r.get("metadata", {}).get("ndoc_id")
        })

        # 후보 문서 정보 저장
        doc_info = {}
        for r in notion_results:
            ndoc_id = r.get("metadata", {}).get("ndoc_id", "")
            if ndoc_id and ndoc_id not in doc_info:
                doc_info[ndoc_id] = {
                    "ndoc_id": ndoc_id,
                    "ndoc_title": r.get("metadata", {}).get("ndoc_title", ""),
                    "url": r.get("metadata", {}).get("url", "")
                }

        # 2단계: 영상 청크와 후보 노션 청크 비교
        doc_scores = defaultdict(float)

        for chunk in transcript_chunks:
            chunk_query = chunk.get("text", "")

            # 후보 문서 내에서만 검색
            results = chroma.search_notion_chunks(
                query=chunk_query,
                top_k=5,
                ndoc_id=candidate_ndoc_ids
            )

            for result in results:
                ndoc_id = result.get("metadata", {}).get("ndoc_id", "")
                if ndoc_id:
                    doc_scores[ndoc_id] += result.get("score", 0)

        # 점수 기준 정렬
        sorted_docs = sorted(
            doc_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )

        # Top K 반환
        recommendations = []
        for ndoc_id, score in sorted_docs[:top_k]:
            if ndoc_id in doc_info:
                rec = doc_info[ndoc_id].copy()
                rec["score"] = score
                recommendations.append(rec)

        return {
            "success": True,
            "recommendations": recommendations,
            "error": None
        }

    except Exception as e:
        return {
            "success": False,
            "recommendations": [],
            "error": str(e)
        }


# ============================================================
# [4] 채팅용 컨텍스트 검색 (RAG 파이프라인)
# ============================================================

def search_contexts(
    query: str,
    video_id: str = None,
    top_k: int = 5
) -> List[Dict[str, Any]]:
    """
    채팅용 컨텍스트 검색 (Bi-Encoder + Cross-Encoder)

    RAG 파이프라인을 통해 검색 및 리랭킹을 수행합니다.
    chatbot 에이전트에서 이 결과를 컨텍스트로 활용합니다.

    Args:
        query: 사용자 질문
        video_id: 특정 영상 ID (선택)
        top_k: 반환할 결과 수

    Returns:
        리랭킹된 관련 청크 리스트
        [
            {
                "id": str,
                "document": str,
                "metadata": {...},
                "score": float,
                "rerank_score": float,
                "source_type": "video" | "notion"
            }
        ]
    """
    if not query:
        return []

    rag = get_rag()
    return rag.retrieve(query=query, video_id=video_id, top_k=top_k)


# ============================================================
# [5] 키워드 기반 노션 문서 검색
# ============================================================

def search_notion_by_keyword(
    keyword: str,
    top_k: int = 5
) -> Dict[str, Any]:
    """
    키워드로 노션 문서 검색

    사용자가 키워드 클릭 후 "노션에서 찾아줘"를 선택했을 때 호출됩니다.
    노션 청크만 검색하여 관련 문서를 반환합니다.

    Args:
        keyword: 검색 키워드
        top_k: 반환할 결과 수

    Returns:
        {
            "success": bool,
            "keyword": str,
            "results": [
                {
                    "ndoc_id": str,
                    "ndoc_title": str,
                    "url": str,
                    "text": str,
                    "score": float
                }
            ],
            "error": str | None
        }
    """
    try:
        if not keyword:
            return {
                "success": False,
                "keyword": keyword,
                "results": [],
                "error": "키워드가 비어있습니다"
            }

        chroma = get_vector_store()

        # 노션 청크에서만 검색
        results = chroma.search_notion_chunks(
            query=keyword,
            top_k=top_k * 2  # 중복 제거를 위해 더 많이 가져옴
        )

        if not results:
            return {
                "success": True,
                "keyword": keyword,
                "results": [],
                "error": None
            }

        # 문서별로 그룹화하여 최고 점수 청크 선택
        doc_best = {}
        for r in results:
            metadata = r.get("metadata", {})
            ndoc_id = metadata.get("ndoc_id", "")
            if not ndoc_id:
                continue

            score = r.get("score", 0)
            if ndoc_id not in doc_best or score > doc_best[ndoc_id]["score"]:
                doc_best[ndoc_id] = {
                    "ndoc_id": ndoc_id,
                    "ndoc_title": metadata.get("ndoc_title", ""),
                    "url": metadata.get("url", ""),
                    "text": r.get("document", ""),
                    "score": score
                }

        # 점수순 정렬
        sorted_docs = sorted(
            doc_best.values(),
            key=lambda x: x["score"],
            reverse=True
        )[:top_k]

        return {
            "success": True,
            "keyword": keyword,
            "results": sorted_docs,
            "error": None
        }

    except Exception as e:
        return {
            "success": False,
            "keyword": keyword,
            "results": [],
            "error": str(e)
        }


# ============================================================
# 유틸리티 함수
# ============================================================

def get_stats() -> Dict[str, int]:
    """벡터 DB 통계 조회"""
    chroma = get_vector_store()
    return chroma.get_stats()


def reset_db():
    """벡터 DB 초기화"""
    chroma = get_vector_store()
    chroma.reset()
