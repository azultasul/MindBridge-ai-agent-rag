"""Video API 스키마."""

from pydantic import BaseModel, Field


class VideoAnalysisRequest(BaseModel):
    """영상 분석 요청 스키마."""

    url: str = Field(..., description="YouTube 영상 URL", min_length=1)

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"},
                {"url": "https://youtu.be/dQw4w9WgXcQ"},
            ]
        }
    }


class VideoMetadata(BaseModel):
    """영상 메타데이터."""

    video_id: str
    title: str
    channel: str
    duration: int = Field(..., description="영상 길이 (초)")
    thumbnail_url: str
    published_at: str


class SummarySection(BaseModel):
    """요약 섹션."""

    timestamp: str = Field(..., description="타임스탬프 (MM:SS)")
    title: str = Field(..., description="섹션 소제목")
    points: list[str] = Field(..., description="핵심 내용 리스트")


class VideoSummary(BaseModel):
    """영상 요약."""

    one_line_summary: str = Field(..., description="한 줄 요약")
    sections: list[SummarySection] = Field(..., description="섹션별 요약")


class TranscriptChunk(BaseModel):
    """자막 청크."""

    start: float = Field(..., description="시작 시간 (초)")
    end: float = Field(..., description="종료 시간 (초)")
    text: str = Field(..., description="자막 텍스트")


class VideoAnalysisResponse(BaseModel):
    """영상 분석 응답 스키마."""

    success: bool
    error: str | None = None
    metadata: VideoMetadata | None = None
    summary: VideoSummary | None = None
    keywords: list[str] = Field(default_factory=list, description="핵심 키워드 3개")
    transcript_chunks: list[TranscriptChunk] = Field(
        default_factory=list, description="청킹된 자막"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "success": True,
                    "metadata": {
                        "video_id": "dQw4w9WgXcQ",
                        "title": "샘플 영상",
                        "channel": "샘플 채널",
                        "duration": 300,
                        "thumbnail_url": "https://img.youtube.com/vi/dQw4w9WgXcQ/maxresdefault.jpg",
                        "published_at": "20230101",
                    },
                    "summary": {
                        "one_line_summary": "이 영상은 샘플 내용을 다룹니다.",
                        "sections": [
                            {
                                "timestamp": "00:00",
                                "title": "도입",
                                "points": ["첫 번째 포인트", "두 번째 포인트"],
                            }
                        ],
                    },
                    "keywords": ["키워드1", "키워드2", "키워드3"],
                    "transcript_chunks": [
                        {"start": 0.0, "end": 60.0, "text": "자막 내용..."}
                    ],
                }
            ]
        }
    }
