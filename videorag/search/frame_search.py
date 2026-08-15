from videorag.clip_model import encode_text
from videorag.db import get_connection
from videorag.models import FrameResult


def search_frames(video_id: str, query: str, top_k: int = 10) -> list[FrameResult]:
    query_vec = encode_text(query)
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT timestamp_sec, frame_path, 1 - (embedding <=> %s) AS score "
            "FROM frame_embeddings WHERE video_id = %s "
            "ORDER BY embedding <=> %s LIMIT %s",
            (query_vec, video_id, query_vec, top_k),
        ).fetchall()
    return [FrameResult(timestamp_sec=r[0], frame_path=r[1], score=r[2]) for r in rows]
