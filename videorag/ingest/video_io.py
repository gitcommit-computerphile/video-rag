"""ffmpeg wrappers for audio extraction, frame extraction, and duration probing.

Uses the static ffmpeg binary bundled by imageio-ffmpeg (installed inside .venv),
so no system-wide ffmpeg install is required.
"""

import re
import subprocess
from pathlib import Path

import imageio_ffmpeg

FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()

_DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)")


def _run_ffmpeg(args: list[str]) -> str:
    result = subprocess.run([FFMPEG_EXE, *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed (args={args}):\n{result.stderr[-2000:]}")
    return result.stderr


def probe_duration_sec(video_path: str) -> float:
    # ffmpeg -i with no output prints stream info (incl. Duration) to stderr and
    # exits non-zero; that's expected here, so we parse stderr directly rather
    # than relying on the exit code.
    result = subprocess.run([FFMPEG_EXE, "-i", video_path], capture_output=True, text=True)
    match = _DURATION_RE.search(result.stderr)
    if not match:
        raise RuntimeError(f"Could not determine duration for {video_path}:\n{result.stderr[-2000:]}")
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def extract_audio(video_path: str, output_path: str) -> None:
    _run_ffmpeg([
        "-y", "-i", video_path,
        "-vn", "-acodec", "libmp3lame", "-ar", "16000", "-ac", "1",
        output_path,
    ])


def extract_frames(video_path: str, output_dir: str, interval_sec: float) -> list[tuple[float, str]]:
    """Sample frames at a fixed interval. Returns [(timestamp_sec, frame_path), ...]."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pattern = str(out_dir / "frame_%06d.jpg")
    fps = 1 / interval_sec
    _run_ffmpeg([
        "-y", "-i", video_path,
        "-vf", f"fps={fps}", "-qscale:v", "2",
        pattern,
    ])
    frame_files = sorted(out_dir.glob("frame_*.jpg"))
    return [(idx * interval_sec, str(path)) for idx, path in enumerate(frame_files)]
