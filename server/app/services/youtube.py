"""YouTube 영상 자막 추출 서비스."""

import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    NoTranscriptFound,
    TranscriptsDisabled,
    VideoUnavailable,
)

from app.core.config import settings


@dataclass
class TranscriptSegment:
    """자막 세그먼트."""

    text: str
    start: float
    duration: float

    @property
    def end(self) -> float:
        return self.start + self.duration

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "start": self.start,
            "end": self.end,
            "duration": self.duration,
        }


@dataclass
class VideoMetadata:
    """영상 메타데이터."""

    video_id: str
    title: str
    channel: str
    duration: int  # seconds
    thumbnail_url: str
    published_at: str

    def to_dict(self) -> dict:
        return {
            "video_id": self.video_id,
            "title": self.title,
            "channel": self.channel,
            "duration": self.duration,
            "thumbnail_url": self.thumbnail_url,
            "published_at": self.published_at,
        }


def extract_video_id(url: str) -> str | None:
    """YouTube URL에서 video_id를 추출합니다."""
    patterns = [
        r"(?:youtube\.com\/watch\?v=|youtu\.be\/)([^&\n?#]+)",
        r"youtube\.com\/embed\/([^&\n?#]+)",
        r"youtube\.com\/v\/([^&\n?#]+)",
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)

    return None


def get_transcript(video_id: str) -> list[TranscriptSegment]:
    """YouTube 영상의 자막을 가져옵니다.

    Args:
        video_id: YouTube 영상 ID

    Returns:
        자막 세그먼트 리스트

    Raises:
        ValueError: 자막을 가져올 수 없는 경우
    """
    try:
        # YouTubeTranscriptApi 인스턴스 생성 (v1.x 이상)
        ytt_api = YouTubeTranscriptApi()

        # 한국어 자막 우선, 없으면 영어
        try:
            raw_transcript = ytt_api.fetch(video_id, languages=["ko", "en"])
        except NoTranscriptFound:
            # 사용 가능한 아무 자막이나 가져오기
            transcript_list = ytt_api.list(video_id)
            available_languages = [t.language_code for t in transcript_list]
            if available_languages:
                raw_transcript = ytt_api.fetch(video_id, languages=available_languages)
            else:
                raise NoTranscriptFound(video_id, available_languages, None)

        return [
            TranscriptSegment(
                text=segment.text,
                start=segment.start,
                duration=segment.duration,
            )
            for segment in raw_transcript
        ]

    except TranscriptsDisabled:
        raise ValueError(f"영상 {video_id}의 자막이 비활성화되어 있습니다.")
    except VideoUnavailable:
        raise ValueError(f"영상 {video_id}을 찾을 수 없습니다.")
    except NoTranscriptFound:
        # Whisper 폴백 시도
        return get_transcript_via_whisper(video_id)


def get_transcript_via_whisper(video_id: str) -> list[TranscriptSegment]:
    """Whisper API를 사용하여 자막을 생성합니다.

    Args:
        video_id: YouTube 영상 ID

    Returns:
        자막 세그먼트 리스트

    Raises:
        ValueError: 오디오 추출 또는 STT 실패 시
    """
    import subprocess
    from openai import OpenAI

    client = OpenAI(api_key=settings.OPENAI_API_KEY)

    with tempfile.TemporaryDirectory() as tmpdir:
        audio_path = Path(tmpdir) / "audio.mp3"

        # yt-dlp로 오디오 다운로드
        try:
            subprocess.run(
                [
                    "yt-dlp",
                    "-x",
                    "--audio-format",
                    "mp3",
                    "-o",
                    str(audio_path),
                    "--js-runtimes", "node",  # Use Node.js for JavaScript extraction
                    f"https://www.youtube.com/watch?v={video_id}",
                ],
                check=True,
                capture_output=True,
            )
        except subprocess.CalledProcessError as e:
            raise ValueError(f"오디오 다운로드 실패: {e.stderr.decode()}")

        # 실제 파일 경로 찾기 (yt-dlp가 확장자를 자동으로 추가할 수 있음)
        audio_files = list(Path(tmpdir).glob("audio.*"))
        if not audio_files:
            raise ValueError("오디오 파일을 찾을 수 없습니다.")

        actual_audio_path = audio_files[0]

        # Whisper API로 STT
        try:
            with open(actual_audio_path, "rb") as audio_file:
                response = client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    response_format="verbose_json",
                    timestamp_granularities=["segment"],
                )
        except Exception as e:
            raise ValueError(f"Whisper STT 실패: {e}")

        segments = []
        for segment in response.segments:
            segments.append(
                TranscriptSegment(
                    text=segment["text"].strip(),
                    start=segment["start"],
                    duration=segment["end"] - segment["start"],
                )
            )

        return segments


def get_video_metadata(video_id: str) -> VideoMetadata:
    """YouTube 영상의 메타데이터를 가져옵니다.

    yt-dlp를 사용하여 메타데이터를 추출합니다.
    """
    import subprocess
    import json

    try:
        result = subprocess.run(
            [
                "yt-dlp",
                "-j",  # JSON 출력
                "--no-download",
                "--js-runtimes", "node",  # Use Node.js for JavaScript extraction
                f"https://www.youtube.com/watch?v={video_id}",
            ],
            check=True,
            capture_output=True,
            text=True,
        )

        data = json.loads(result.stdout)

        return VideoMetadata(
            video_id=video_id,
            title=data.get("title", ""),
            channel=data.get("channel", data.get("uploader", "")),
            duration=data.get("duration", 0),
            thumbnail_url=data.get("thumbnail", f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"),
            published_at=data.get("upload_date", ""),
        )

    except subprocess.CalledProcessError as e:
        raise ValueError(f"메타데이터 추출 실패: {e.stderr}")
    except json.JSONDecodeError:
        raise ValueError("메타데이터 파싱 실패")


def chunk_transcript(
    segments: list[TranscriptSegment],
    chunk_duration: float = 300.0,  # 5분
) -> list[dict]:
    """자막을 시간 단위로 청킹합니다.

    Args:
        segments: 자막 세그먼트 리스트
        chunk_duration: 청크 길이 (초)

    Returns:
        청킹된 자막 리스트
    """
    if not segments:
        return []

    chunks = []
    current_chunk = {
        "start": segments[0].start,
        "end": 0.0,
        "text": "",
    }

    for segment in segments:
        # 청크 길이 초과 시 새 청크 시작
        if segment.start - current_chunk["start"] >= chunk_duration and current_chunk["text"]:
            current_chunk["end"] = segment.start
            chunks.append(current_chunk)
            current_chunk = {
                "start": segment.start,
                "end": 0.0,
                "text": "",
            }

        current_chunk["text"] += " " + segment.text
        current_chunk["end"] = segment.end

    # 마지막 청크 추가
    if current_chunk["text"]:
        current_chunk["text"] = current_chunk["text"].strip()
        chunks.append(current_chunk)

    return chunks


def format_timestamp(seconds: float) -> str:
    """초를 MM:SS 또는 HH:MM:SS 형식으로 변환합니다."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)

    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def chunk_for_vector_db(
    segments: list[TranscriptSegment],
    video_id: str,
    metadata: dict,
    chunk_duration: float = 60.0,  # 1분
    overlap_duration: float = 5.0,  # 5초 오버랩
) -> list[dict]:
    """벡터 DB용 자막 청킹 (60초 단위 + 5초 오버랩).

    Args:
        segments: 자막 세그먼트 리스트
        video_id: YouTube 영상 ID
        metadata: 영상 메타데이터 (title, channel 등)
        chunk_duration: 청크 길이 (초, 기본 60초)
        overlap_duration: 오버랩 길이 (초, 기본 5초)

    Returns:
        벡터 DB 저장용 청크 리스트
        각 청크는 {"text": str, "metadata": dict} 형태
    """
    if not segments:
        return []

    chunks = []
    current_text = []
    current_start = segments[0].start if segments else 0.0
    chunk_index = 0

    for segment in segments:
        # 청크 길이 초과 시 새 청크 생성
        if segment.start - current_start >= chunk_duration:
            text = " ".join(current_text).strip()
            if len(text) >= 20:  # 최소 길이 필터
                chunks.append({
                    "text": text,
                    "metadata": {
                        "video_id": video_id,
                        "segment_id": f"{video_id}_{int(current_start)}",
                        "video_title": metadata.get("title", ""),
                        "video_channel": metadata.get("channel", ""),
                        "video_url": f"https://youtu.be/{video_id}",
                        "start": current_start,
                        "chunk_index": chunk_index,
                        "timestamp_link": f"https://youtu.be/{video_id}?t={int(current_start)}",
                        "formatted_timestamp": format_timestamp(current_start),
                    },
                })
                chunk_index += 1

            # 오버랩 처리 (마지막 5초 유지)
            overlap_start = max(0, segment.start - overlap_duration)
            current_text = [
                s.text for s in segments
                if overlap_start <= s.start < segment.start
            ]
            current_start = segment.start

        current_text.append(segment.text)

    # 마지막 청크 추가
    if current_text:
        text = " ".join(current_text).strip()
        if len(text) >= 20:
            chunks.append({
                "text": text,
                "metadata": {
                    "video_id": video_id,
                    "segment_id": f"{video_id}_{int(current_start)}",
                    "video_title": metadata.get("title", ""),
                    "video_channel": metadata.get("channel", ""),
                    "video_url": f"https://youtu.be/{video_id}",
                    "start": current_start,
                    "chunk_index": chunk_index,
                    "timestamp_link": f"https://youtu.be/{video_id}?t={int(current_start)}",
                    "formatted_timestamp": format_timestamp(current_start),
                },
            })

    return chunks
