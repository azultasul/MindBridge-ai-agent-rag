"""YouTube 영상 자막 추출 서비스 (yt-dlp 기반)."""

import json
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.core.config import settings


# Whisper 모델 캐싱 (한 번 로드 후 재사용)
@lru_cache(maxsize=1)
def _get_whisper_model():
    """Whisper 모델을 로드하고 캐싱합니다."""
    from faster_whisper import WhisperModel
    print("  [Whisper] 모델 로딩 중 (최초 1회)...")
    model = WhisperModel("tiny", device="cpu", compute_type="int8")
    print("  [Whisper] 모델 로딩 완료")
    return model


def _get_yt_dlp_path() -> str:
    """가상환경의 yt-dlp 경로를 반환합니다."""
    # Python 실행 파일의 부모 디렉토리에서 yt-dlp 찾기
    venv_bin = Path(sys.executable).parent
    yt_dlp_path = venv_bin / "yt-dlp"
    if yt_dlp_path.exists():
        return str(yt_dlp_path)
    return "yt-dlp"  # 시스템 PATH에서 찾기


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


def _get_ffmpeg_path() -> str | None:
    """imageio-ffmpeg의 ffmpeg 경로를 반환합니다."""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _get_yt_dlp_base_args() -> list[str]:
    """yt-dlp 기본 인자를 반환합니다 (쿠키, JS 런타임, ffmpeg, 브라우저 위장 포함)."""
    args = [_get_yt_dlp_path()]

    # 브라우저 위장 (curl_cffi 필요)
    args.extend(["--impersonate", "chrome-131"])

    # Node.js 런타임 사용 (n challenge 해결용)
    args.extend(["--js-runtimes", "node"])

    # ffmpeg 경로 설정
    ffmpeg_path = _get_ffmpeg_path()
    if ffmpeg_path:
        args.extend(["--ffmpeg-location", ffmpeg_path])

    # 쿠키 파일이 설정되어 있으면 추가
    cookies_path = getattr(settings, "YOUTUBE_COOKIES_PATH", "")
    if cookies_path:
        # 상대경로인 경우 프로젝트 루트 기준으로 변환
        cookies_file = Path(cookies_path)
        if not cookies_file.is_absolute():
            # settings 파일 위치 기준으로 프로젝트 루트 찾기
            project_root = Path(__file__).parent.parent.parent
            cookies_file = project_root / cookies_path

        if cookies_file.exists():
            print(f"  [yt-dlp] 쿠키 파일 사용: {cookies_file}")
            args.extend(["--cookies", str(cookies_file)])
        else:
            print(f"  [yt-dlp] 쿠키 파일 없음: {cookies_file}")

    return args


def get_transcript(video_id: str) -> list[TranscriptSegment]:
    """YouTube 영상의 자막을 가져옵니다 (yt-dlp 사용).

    Args:
        video_id: YouTube 영상 ID

    Returns:
        자막 세그먼트 리스트

    Raises:
        ValueError: 자막을 가져올 수 없는 경우
    """
    start_time = time.time()
    print(f"  [자막] yt-dlp로 자막 다운로드 시도...")

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = Path(tmpdir) / "subtitle"

        # yt-dlp 기본 인자 (쿠키 포함)
        base_args = _get_yt_dlp_base_args()

        # 최대 2번 재시도 (429 에러 대응)
        max_retries = 2
        last_error = None

        for attempt in range(max_retries + 1):
            try:
                if attempt > 0:
                    wait_time = 3 * attempt  # 3초, 6초 대기
                    print(f"  [자막] {wait_time}초 대기 후 재시도 ({attempt + 1}/{max_retries + 1})...")
                    time.sleep(wait_time)

                # yt-dlp로 자막 다운로드 (JSON3 형식)
                result = subprocess.run(
                    base_args + [
                        "--write-subs",       # 수동 자막
                        "--write-auto-subs",  # 자동생성 자막
                        "--sub-langs", "ko,en,ko.*,en.*",  # 한국어/영어 모든 변형
                        "--sub-format", "json3",
                        "--skip-download",
                        "-o", str(output_path / video_id),
                        f"https://www.youtube.com/watch?v={video_id}",
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                print(f"  [자막] yt-dlp 완료: {time.time() - start_time:.1f}초")
                # 다운로드된 파일 확인
                downloaded_files = list(Path(tmpdir).glob("*"))
                print(f"  [자막] 다운로드된 파일: {[f.name for f in downloaded_files]}")
                break  # 성공 시 루프 탈출

            except subprocess.CalledProcessError as e:
                last_error = e
                error_msg = e.stderr[:500] if e.stderr else 'no error message'
                print(f"  [자막] yt-dlp 시도 {attempt + 1} 실패: {error_msg}")

                # 429가 아니면 바로 Whisper로 폴백
                if "429" not in str(e.stderr):
                    break

        else:
            # 모든 재시도 실패 시 Whisper 폴백
            print(f"  [자막] Whisper 폴백...")
            return get_transcript_via_whisper(video_id)

        if last_error and "429" in str(last_error.stderr):
            print(f"  [자막] Whisper 폴백...")
            return get_transcript_via_whisper(video_id)

        # 다운로드된 자막 파일 찾기
        subtitle_files = list(Path(tmpdir).glob("*.json3"))
        if not subtitle_files:
            # 자막이 없으면 Whisper 폴백
            print(f"  [자막] 자막 파일 없음, Whisper 폴백...")
            return get_transcript_via_whisper(video_id)

        # 한국어 우선, 없으면 영어
        subtitle_file = None
        for lang in ["ko", "en"]:
            for f in subtitle_files:
                if lang in f.name.lower():
                    subtitle_file = f
                    break
            if subtitle_file:
                break

        if not subtitle_file:
            subtitle_file = subtitle_files[0]

        # JSON3 파싱
        try:
            with open(subtitle_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError):
            return get_transcript_via_whisper(video_id)

        segments = []
        for event in data.get("events", []):
            if "segs" not in event:
                continue

            text = "".join(seg.get("utf8", "") for seg in event["segs"]).strip()
            if not text or text == "\n":
                continue

            start_ms = event.get("tStartMs", 0)
            duration_ms = event.get("dDurationMs", 0)

            segments.append(
                TranscriptSegment(
                    text=text,
                    start=start_ms / 1000.0,
                    duration=duration_ms / 1000.0,
                )
            )

        if not segments:
            return get_transcript_via_whisper(video_id)

        return segments


def get_transcript_via_whisper(video_id: str) -> list[TranscriptSegment]:
    """로컬 Whisper (faster-whisper)를 사용하여 자막을 생성합니다.

    Args:
        video_id: YouTube 영상 ID

    Returns:
        자막 세그먼트 리스트

    Raises:
        ValueError: 오디오 추출 또는 STT 실패 시
    """
    total_start = time.time()

    with tempfile.TemporaryDirectory() as tmpdir:
        audio_path = Path(tmpdir) / "audio"

        # yt-dlp 기본 인자 (쿠키 포함)
        base_args = _get_yt_dlp_base_args()

        # yt-dlp로 오디오 다운로드 (음성 인식용 최적화)
        download_start = time.time()
        print(f"  [Whisper] 오디오 다운로드 중...")
        try:
            subprocess.run(
                base_args + [
                    "-x",
<<<<<<< Updated upstream
                    "--audio-format",
                    "mp3",
                    "-o",
                    str(audio_path),
                    "--js-runtimes", "node",  # Use Node.js for JavaScript extraction
=======
                    "--audio-format", "mp3",
                    "--audio-quality", "9",  # 최저 품질 (음성 인식에는 충분)
                    "--postprocessor-args", "ffmpeg:-ac 1 -ar 16000",  # 모노, 16kHz (Whisper 최적)
                    "-o", str(audio_path),
>>>>>>> Stashed changes
                    f"https://www.youtube.com/watch?v={video_id}",
                ],
                check=True,
                capture_output=True,
            )
            print(f"  [Whisper] 오디오 다운로드 완료: {time.time() - download_start:.1f}초")
        except subprocess.CalledProcessError as e:
            raise ValueError(f"오디오 다운로드 실패: {e.stderr.decode()}")

        # 실제 파일 경로 찾기 (yt-dlp가 확장자를 자동으로 추가할 수 있음)
        audio_files = list(Path(tmpdir).glob("audio.*"))
        if not audio_files:
            raise ValueError("오디오 파일을 찾을 수 없습니다.")

        actual_audio_path = audio_files[0]

        # faster-whisper로 STT (캐싱된 모델 사용)
        stt_start = time.time()
        print(f"  [Whisper] 음성인식 중 (tiny 모델, 캐싱됨)...")
        try:
            model = _get_whisper_model()
            result_segments, _ = model.transcribe(
                str(actual_audio_path),
                language="ko",
                vad_filter=True,  # 음성 구간만 처리
                beam_size=1,      # 빠른 디코딩
            )
        except Exception as e:
            raise ValueError(f"Whisper STT 실패: {e}")

        segments = []
        for segment in result_segments:
            segments.append(
                TranscriptSegment(
                    text=segment.text.strip(),
                    start=segment.start,
                    duration=segment.end - segment.start,
                )
            )

        print(f"  [Whisper] 음성인식 완료: {time.time() - stt_start:.1f}초")
        print(f"  [Whisper] 총 소요: {time.time() - total_start:.1f}초")
        return segments


def get_video_metadata(video_id: str) -> VideoMetadata:
    """YouTube 영상의 메타데이터를 가져옵니다.

    yt-dlp를 사용하여 메타데이터를 추출합니다.
    """
    # yt-dlp 기본 인자 (쿠키 포함)
    base_args = _get_yt_dlp_base_args()

    try:
        result = subprocess.run(
            base_args + [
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
