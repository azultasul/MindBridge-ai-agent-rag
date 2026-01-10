"""
Agent Librarian - 벡터 DB 기반 RAG 서비스

기능:
1. 유튜브 영상 분석 결과를 벡터DB에 저장
2. 노션 문서 연동 결과를 벡터DB에 저장
3. 영상 기반으로 관련 노션 문서 Top 3 추천
4. 영상 + 노션 내용을 기반으로 RAG 채팅

사용 예시:
    from app.agents.agent_librarian.tools import (
        store_video_analysis,
        store_notion_documents,
        recommend_related_docs,
        rag_chat
    )
"""
