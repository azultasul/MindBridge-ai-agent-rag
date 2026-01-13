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


class ConceptInfo(BaseModel):
    """핵심 개념 정보."""

    term: str = Field(..., description="용어명")
    definition: str = Field(..., description="정의/설명")
    timestamp: str = Field(..., description="등장 시점 (MM:SS)")
    context: str = Field(..., description="맥락 문장")


class KeyMoment(BaseModel):
    """핵심 순간 정보."""

    timestamp: str = Field(..., description="타임스탬프 (MM:SS)")
    type: str = Field(
        ...,
        description="순간 유형 (intro, key_point, example, warning, tip, conclusion)",
    )
    description: str = Field(..., description="순간 설명")
    importance: int = Field(..., ge=1, le=5, description="중요도 (1-5)")


class RecommendedDoc(BaseModel):
    """추천 노션 문서 정보."""

    ndoc_id: str = Field(..., description="노션 문서 ID")
    ndoc_title: str = Field(..., description="노션 문서 제목")
    url: str = Field(..., description="노션 문서 URL")
    score: float = Field(..., description="추천 점수")


class VideoRecommendResponse(BaseModel):
    """영상 기반 노션 문서 추천 응답 스키마."""

    success: bool
    error: str | None = None
    recommendations: list[RecommendedDoc] = Field(
        default_factory=list, description="추천 노션 문서 리스트"
    )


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
    concepts: list[ConceptInfo] = Field(
        default_factory=list, description="핵심 개념 리스트"
    )
    key_moments: list[KeyMoment] = Field(
        default_factory=list, description="핵심 순간 리스트"
    )
    recommendations: list[RecommendedDoc] = Field(
        default_factory=list, description="추천 노션 문서 리스트"
    )
    summary_markdown: str | None = Field(
        default=None, description="마크다운 형식 요약"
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
                    "concepts": [
                        {
                            "term": "머신러닝",
                            "definition": "데이터를 기반으로 학습하는 AI 기술",
                            "timestamp": "02:30",
                            "context": "머신러닝이란 기계가 스스로 학습하는...",
                        }
                    ],
                    "key_moments": [
                        {
                            "timestamp": "00:00",
                            "type": "intro",
                            "description": "영상 주제 소개",
                            "importance": 3,
                        },
                        {
                            "timestamp": "05:30",
                            "type": "key_point",
                            "description": "핵심 개념 설명",
                            "importance": 5,
                        },
                    ],
                    "recommendations": [
                        {
                            "ndoc_id": "abc123",
                            "ndoc_title": "머신러닝 기초 노트",
                            "url": "https://notion.so/abc123",
                            "score": 0.85,
                        }
                    ],
                }
            ]
        }
    }
