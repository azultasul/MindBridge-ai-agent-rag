"""Video API 라우트."""

import logging

from fastapi import APIRouter, HTTPException

from app.api.schemas.video import (
    VideoAnalysisRequest,
    VideoAnalysisResponse,
    VideoRecommendResponse,
)
from app.agents.video_analyst import run_video_analyst
from app.agents.agent_librarian.tools import recommend_docs
from app.services.vector_store import VectorStore

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/video", tags=["video"])


@router.post("/analyze", response_model=VideoAnalysisResponse)
def analyze_video(request: VideoAnalysisRequest):
    """YouTube 영상을 분석합니다.

    영상의 자막을 추출하고, 요약과 키워드를 생성합니다.
    """
    try:
        result = run_video_analyst(request.url)

        if not result["success"]:
            return VideoAnalysisResponse(
                success=False,
                error=result.get("error", "알 수 없는 오류가 발생했습니다."),
            )

        # 관련 노션 문서 추천
        recommendations = []
        try:
            rec_result = recommend_docs(result)
            if rec_result.get("success"):
                recommendations = rec_result.get("recommendations", [])
                logger.info(f"추천 문서 {len(recommendations)}개 반환")
        except Exception as e:
            logger.warning(f"문서 추천 실패 (무시): {e}")

        return VideoAnalysisResponse(
            success=True,
            metadata=result.get("metadata"),
            summary=result.get("summary"),
            keywords=result.get("keywords", []),
            transcript_chunks=result.get("transcript_chunks", []),
            concepts=result.get("concepts", []),
            key_moments=result.get("key_moments", []),
            recommendations=recommendations,
            summary_markdown=result.get("summary_markdown"),
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{video_id}/recommend", response_model=VideoRecommendResponse)
def get_video_recommendations(video_id: str):
    """저장된 영상에 대한 노션 문서 추천.

    영상 분석 후 노션을 동기화한 경우, 이 엔드포인트로 추천을 다시 요청할 수 있습니다.
    """
    try:
        vector_store = VectorStore()
        video_info = vector_store.get_video_info(video_id)

        if not video_info:
            return VideoRecommendResponse(
                success=False,
                error="영상 정보를 찾을 수 없습니다",
            )

        rec_result = recommend_docs(video_info)

        if not rec_result.get("success"):
            return VideoRecommendResponse(
                success=False,
                error=rec_result.get("error"),
            )

        return VideoRecommendResponse(
            success=True,
            recommendations=rec_result.get("recommendations", []),
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
