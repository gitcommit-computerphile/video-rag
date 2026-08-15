"""Orchestrates one conversational turn: condense -> retrieve -> fuse -> answer -> persist."""

from typing import Callable

from videorag.chat import store
from videorag.chat.agent import answer, condense_query
from videorag.config import settings
from videorag.models import FusedResult
from videorag.search.fusion import reciprocal_rank_fusion
from videorag.search.frame_search import search_frames
from videorag.search.transcript_search import search_transcript


def ask(
    session_id: str,
    video_id: str,
    query: str,
    on_progress: Callable[[str], None] | None = None,
) -> tuple[str, list[FusedResult]]:
    def report(step: str) -> None:
        if on_progress:
            on_progress(step)

    history = store.get_messages(session_id)

    report("Understanding question")
    search_query = condense_query(history, query)

    report("Searching video")
    frame_hits = search_frames(video_id, search_query, top_k=settings.retrieval_top_k)
    transcript_hits = search_transcript(video_id, search_query, top_k=settings.retrieval_top_k)
    fused = reciprocal_rank_fusion(frame_hits, transcript_hits)

    report("Writing answer")
    reply = answer(query, fused, history, search_query=search_query)

    store.add_message(session_id, "user", query)
    store.add_message(
        session_id, "assistant", reply, citations=[r.to_citation() for r in fused]
    )

    # Name the chat after its opening question so the sidebar is scannable.
    if not history:
        title = query.strip()
        if len(title) > store.TITLE_MAX_LEN:
            title = title[: store.TITLE_MAX_LEN - 1].rstrip() + "…"
        store.rename_session(session_id, title)

    return reply, fused
