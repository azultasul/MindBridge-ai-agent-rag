"""
Librarian Agent Tools

LangGraph 노드에서 사용하는 도구(함수)들을 정의합니다.
"""

import json
from typing import List, Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from app.agents.librarian.services.embedding import EmbeddingService
from app.agents.librarian.services.chroma_service import ChromaService
from app.agents.librarian.services.notion_service import NotionService
from app.agents.librarian.prompts import build_rerank_prompt


def format_summary_for_embedding(summary: Dict[str, Any]) -> str:
    """
    Video Analysis 요약 구조를 임베딩용 텍스트로 변환

    Args:
        summary: {"one_line_summary": "...", "sections": [...]}

    Returns:
        임베딩에 적합한 텍스트
    """
    parts = []

    # 한 줄 요약
    one_line = summary.get("one_line_summary", "")
    if one_line:
        parts.append(f"요약: {one_line}")

    # 섹션별 요약
    sections = summary.get("sections", [])
    for section in sections:
        timestamp = section.get("timestamp", "")
        title = section.get("title", "")
        points = section.get("points", [])

        section_text = f"[{timestamp}] {title}"
        if points:
            section_text += ": " + ", ".join(points)
        parts.append(section_text)

    return "\n".join(parts)


def store_video_to_vectordb(
    metadata: Dict[str, Any],
    summary: Dict[str, Any],
    keywords: List[str],
    transcript_chunks: List[Dict[str, Any]],
    chroma_service: ChromaService,
    embedding_service: EmbeddingService
) -> bool:
    """
    영상 키워드 + 자막 청크를 벡터 DB에 저장

    Args:
        metadata: 영상 메타데이터 {"video_id": ..., "title": ..., ...}
        keywords: 키워드 리스트 (벡터 DB에 저장)
        transcript_chunks: 자막 청크 리스트 (벡터 DB에 저장)
        chroma_service: ChromaDB 서비스
        embedding_service: 임베딩 서비스

    Returns:
        성공 여부
    """
    video_id = metadata.get("video_id", "")
    video_title = metadata.get("title", "")

    # 1. 키워드 벡터 저장
    keywords_text = ", ".join(keywords)
    combined_text = f"제목: {video_title}\n키워드: {keywords_text}"
    keywords_embedding = embedding_service.create_embedding(combined_text)

    chroma_service.upsert_video_keywords(
        video_id=video_id,
        title=video_title,
        keywords=keywords,
        embedding=keywords_embedding
    )

    # 2. 자막 청크 임베딩 및 저장 (청크가 있는 경우)
    if transcript_chunks:
        chunk_texts = [chunk.get("text", "") for chunk in transcript_chunks]
        chunk_embeddings = embedding_service.create_embeddings_batch(chunk_texts)

        chroma_service.upsert_video_chunks(
            video_id=video_id,
            chunks=transcript_chunks,
            embeddings=chunk_embeddings
        )

    return True


def fetch_notion_documents(
    keywords: List[str],
    notion_access_token: str,
    database_id: str | None = None,
    max_results: int = 10
) -> List[Dict[str, Any]]:
    """
    Notion에서 키워드 기반으로 문서 검색

    Args:
        keywords: 검색 키워드 리스트
        notion_access_token: Notion OAuth 액세스 토큰
        database_id: 특정 데이터베이스 ID (선택)
        max_results: 최대 결과 수

    Returns:
        검색된 Notion 문서 리스트
    """
    notion_service = NotionService(access_token=notion_access_token)

    documents = notion_service.get_documents_with_content(
        keywords=keywords,
        max_results=max_results,
        database_id=database_id
    )

    return documents


def store_notion_to_vectordb(
    documents: List[Dict[str, Any]],
    user_id: str,
    chroma_service: ChromaService,
    embedding_service: EmbeddingService
) -> int:
    """
    Notion 문서들을 벡터 DB에 저장

    Args:
        documents: Notion 문서 리스트
        user_id: 사용자 식별자
        chroma_service: ChromaDB 서비스
        embedding_service: 임베딩 서비스

    Returns:
        저장된 문서 수
    """
    if not documents:
        return 0

    # 문서 텍스트 준비 및 임베딩
    texts = []
    for doc in documents:
        text = embedding_service.combine_text_for_embedding(
            title=doc.get("title", ""),
            content=doc.get("content", ""),
            keywords=doc.get("tags", [])
        )
        texts.append(text)

    embeddings = embedding_service.create_embeddings_batch(texts)

    # 벡터 DB에 저장
    count = chroma_service.upsert_notion_documents(
        documents=documents,
        embeddings=embeddings,
        user_id=user_id
    )

    return count


def search_similar_notion_docs(
    summary: Dict[str, Any],
    keywords: List[str],
    user_id: str,
    chroma_service: ChromaService,
    embedding_service: EmbeddingService,
    top_k: int = 10
) -> List[Dict[str, Any]]:
    """
    영상 요약 기반으로 유사한 Notion 문서 검색

    Args:
        summary: 영상 요약 {"one_line_summary": ..., "sections": [...]}
        keywords: 키워드 리스트
        user_id: 사용자 식별자
        chroma_service: ChromaDB 서비스
        embedding_service: 임베딩 서비스
        top_k: 반환할 결과 수

    Returns:
        유사한 Notion 문서 리스트
    """
    # 요약 텍스트 변환
    summary_text = format_summary_for_embedding(summary)

    # 쿼리 텍스트 생성
    query_text = f"키워드: {', '.join(keywords)}\n요약: {summary_text}"
    query_embedding = embedding_service.create_embedding(query_text)

    # 벡터 검색
    results = chroma_service.search_similar_notion(
        query_embedding=query_embedding,
        user_id=user_id,
        top_k=top_k
    )

    return results


def rerank_documents(
    video_title: str,
    summary: Dict[str, Any],
    keywords: List[str],
    documents: List[Dict[str, Any]],
    top_k: int = 3
) -> List[Dict[str, Any]]:
    """
    LLM을 사용하여 문서 리랭킹

    Args:
        video_title: 영상 제목
        summary: 영상 요약 {"one_line_summary": ..., "sections": [...]}
        keywords: 키워드 리스트
        documents: 벡터 검색 결과 문서 리스트
        top_k: 최종 반환할 문서 수

    Returns:
        리랭킹된 상위 문서 리스트
    """
    if not documents:
        return []

    # 요약 텍스트 변환
    video_summary = format_summary_for_embedding(summary)

    # 문서가 top_k개 이하면 그대로 반환 (리랭킹 불필요)
    if len(documents) <= top_k:
        return [
            {
                "id": doc.get("metadata", {}).get("notion_page_id", doc.get("id", "")),
                "title": doc.get("metadata", {}).get("title", ""),
                "url": doc.get("metadata", {}).get("url", ""),
                "score": doc.get("score", 0),
                "reason": "벡터 유사도 기반 추천"
            }
            for doc in documents
        ]

    # 리랭킹 프롬프트 생성
    prompt = build_rerank_prompt(
        video_title=video_title,
        video_summary=video_summary,
        keywords=keywords,
        documents=documents
    )

    # LLM 호출
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    response = llm.invoke([HumanMessage(content=prompt)])

    # 응답 파싱
    try:
        # JSON 블록 추출
        content = response.content
        if "```json" in content:
            json_str = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            json_str = content.split("```")[1].split("```")[0].strip()
        else:
            json_str = content.strip()

        result = json.loads(json_str)
        recommendations = result.get("recommendations", [])

        # 문서 URL 추가 (원본 검색 결과에서)
        doc_url_map = {}
        for doc in documents:
            metadata = doc.get("metadata", {})
            page_id = metadata.get("notion_page_id", doc.get("id", ""))
            doc_url_map[page_id] = metadata.get("url", "")

        final_results = []
        for rec in recommendations[:top_k]:
            doc_id = rec.get("document_id", "")
            final_results.append({
                "id": doc_id,
                "title": rec.get("title", ""),
                "url": doc_url_map.get(doc_id, ""),
                "score": rec.get("score", 0),
                "reason": rec.get("reason", "")
            })

        return final_results

    except (json.JSONDecodeError, KeyError, IndexError):
        # 파싱 실패 시 벡터 유사도 기반 상위 문서 반환
        return [
            {
                "id": doc.get("metadata", {}).get("notion_page_id", doc.get("id", "")),
                "title": doc.get("metadata", {}).get("title", ""),
                "url": doc.get("metadata", {}).get("url", ""),
                "score": doc.get("score", 0),
                "reason": "벡터 유사도 기반 추천"
            }
            for doc in documents[:top_k]
        ]
