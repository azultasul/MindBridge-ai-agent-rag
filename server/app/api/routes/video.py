"""Video API 라우트."""

from fastapi import APIRouter, HTTPException

from app.api.schemas.video import (
    VideoAnalysisRequest,
    VideoAnalysisResponse,
)
from app.agents.video_analyst import run_video_analyst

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

        return VideoAnalysisResponse(
            success=True,
            metadata=result.get("metadata"),
            summary=result.get("summary"),
            keywords=result.get("keywords", []),
            transcript_chunks=result.get("transcript_chunks", []),
            concepts=result.get("concepts", []),
            key_moments=result.get("key_moments", []),
            summary_markdown=result.get("summary_markdown"),
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
