"""Persistence for chat sessions and messages.

Everything lives in Postgres rather than st.session_state so conversations
survive app restarts and browser refreshes.
"""

import json

from psycopg.types.json import Jsonb

from videorag.db import get_connection
from videorag.models import ChatMessage, ChatSession, Video

TITLE_MAX_LEN = 48


def _to_video(row) -> Video:
    return Video(
        id=str(row[0]), filename=row[1], duration_sec=row[2], status=row[3], path=row[4]
    )


def list_videos() -> list[Video]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, filename, duration_sec, status, path FROM videos "
            "WHERE status = 'ready' ORDER BY created_at DESC"
        ).fetchall()
    return [_to_video(r) for r in rows]


def get_video(video_id: str) -> Video | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, filename, duration_sec, status, path FROM videos WHERE id = %s",
            (video_id,),
        ).fetchone()
    return _to_video(row) if row else None


def delete_video(video_id: str) -> None:
    """Cascades to embeddings, transcript segments, and chat sessions."""
    with get_connection() as conn:
        conn.execute("DELETE FROM videos WHERE id = %s", (video_id,))
        conn.commit()


def list_sessions(video_id: str) -> list[ChatSession]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, video_id, title, updated_at FROM chat_sessions "
            "WHERE video_id = %s ORDER BY updated_at DESC",
            (video_id,),
        ).fetchall()
    return [
        ChatSession(id=str(r[0]), video_id=str(r[1]), title=r[2], updated_at=r[3])
        for r in rows
    ]


def create_session(video_id: str, title: str = "New chat") -> ChatSession:
    with get_connection() as conn:
        row = conn.execute(
            "INSERT INTO chat_sessions (video_id, title) VALUES (%s, %s) "
            "RETURNING id, video_id, title, updated_at",
            (video_id, title),
        ).fetchone()
        conn.commit()
    return ChatSession(id=str(row[0]), video_id=str(row[1]), title=row[2], updated_at=row[3])


def delete_session(session_id: str) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM chat_sessions WHERE id = %s", (session_id,))
        conn.commit()


def rename_session(session_id: str, title: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE chat_sessions SET title = %s WHERE id = %s",
            (title[:TITLE_MAX_LEN], session_id),
        )
        conn.commit()


def get_messages(session_id: str) -> list[ChatMessage]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT role, content, citations FROM chat_messages "
            "WHERE session_id = %s ORDER BY created_at, id",
            (session_id,),
        ).fetchall()
    messages = []
    for role, content, citations in rows:
        if isinstance(citations, str):
            citations = json.loads(citations)
        messages.append(ChatMessage(role=role, content=content, citations=citations or []))
    return messages


def add_message(
    session_id: str, role: str, content: str, citations: list[dict] | None = None
) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO chat_messages (session_id, role, content, citations) "
            "VALUES (%s, %s, %s, %s)",
            (session_id, role, content, Jsonb(citations or [])),
        )
        conn.execute(
            "UPDATE chat_sessions SET updated_at = now() WHERE id = %s", (session_id,)
        )
        conn.commit()


def message_count(session_id: str) -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT count(*) FROM chat_messages WHERE session_id = %s", (session_id,)
        ).fetchone()
    return row[0]
