from videorag.db import get_connection
from videorag.ingest.text_embed import embed_text
from videorag.models import TranscriptResult


def search_transcript(video_id: str, query: str, top_k: int = 10) -> list[TranscriptResult]:
    query_vec = embed_text(query)
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT start_sec, end_sec, text, 1 - (embedding <=> %s) AS score "
            "FROM transcript_segments WHERE video_id = %s "
            "ORDER BY embedding <=> %s LIMIT %s",
            (query_vec, video_id, query_vec, top_k),
        ).fetchall()
    return [
        TranscriptResult(start_sec=r[0], end_sec=r[1], text=r[2], score=r[3])
        for r in rows
    ]
