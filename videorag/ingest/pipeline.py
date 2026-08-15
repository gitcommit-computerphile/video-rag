import tempfile
from pathlib import Path
from typing import Callable

from videorag.config import settings
from videorag.db import get_connection
from videorag.ingest.frame_embed import embed_frames
from videorag.ingest.text_embed import embed_texts
from videorag.ingest.transcribe import transcribe_audio
from videorag.ingest.video_io import extract_audio, extract_frames, probe_duration_sec

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def ingest_video(video_path: str, on_progress: Callable[[str], None] | None = None) -> str:
    def report(step: str) -> None:
        if on_progress:
            on_progress(step)

    video_path = str(Path(video_path).resolve())
    filename = Path(video_path).name

    with get_connection() as conn:
        video_id = conn.execute(
            "INSERT INTO videos (filename, path, status) VALUES (%s, %s, 'processing') "
            "RETURNING id",
            (filename, video_path),
        ).fetchone()[0]
        conn.commit()

    video_id_str = str(video_id)
    frames_dir = DATA_DIR / "frames" / video_id_str

    try:
        duration_sec = probe_duration_sec(video_path)
        if duration_sec > settings.max_video_duration_sec:
            raise ValueError(
                f"Video duration {duration_sec:.0f}s exceeds max "
                f"{settings.max_video_duration_sec:.0f}s (v1 scope limit)"
            )

        with tempfile.TemporaryDirectory() as tmp_dir:
            audio_path = Path(tmp_dir) / "audio.mp3"

            report("Extracting audio")
            extract_audio(video_path, str(audio_path))

            report("Transcribing")
            segments = transcribe_audio(str(audio_path))

        report("Embedding transcript")
        texts = [s.text for s in segments]
        text_embeddings = embed_texts(texts)

        report("Extracting frames")
        frames = extract_frames(video_path, str(frames_dir), settings.frame_interval_sec)

        report("Embedding frames")
        frame_paths = [p for _, p in frames]
        frame_embeddings = embed_frames(frame_paths)

        with get_connection() as conn:
            with conn.cursor() as cur:
                for seg, emb in zip(segments, text_embeddings):
                    cur.execute(
                        "INSERT INTO transcript_segments "
                        "(video_id, start_sec, end_sec, text, embedding) "
                        "VALUES (%s, %s, %s, %s, %s)",
                        (video_id, seg.start_sec, seg.end_sec, seg.text, emb),
                    )
                for (ts, frame_path), emb in zip(frames, frame_embeddings):
                    cur.execute(
                        "INSERT INTO frame_embeddings "
                        "(video_id, timestamp_sec, frame_path, embedding) "
                        "VALUES (%s, %s, %s, %s)",
                        (video_id, ts, frame_path, emb),
                    )
                cur.execute(
                    "UPDATE videos SET status='ready', duration_sec=%s WHERE id=%s",
                    (duration_sec, video_id),
                )
            conn.commit()

        report("Done")
        return video_id_str

    except Exception:
        with get_connection() as conn:
            conn.execute("UPDATE videos SET status='failed' WHERE id=%s", (video_id,))
            conn.commit()
        raise
