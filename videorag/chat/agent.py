"""LLM layer: turns retrieved video context + conversation history into an answer.

Two LLM calls per turn (the first is skipped on the first message of a chat):
  1. condense  - rewrite a history-dependent follow-up ("what happens right after
                 that?") into a standalone query, so retrieval has something to
                 embed that makes sense on its own.
  2. answer    - generate a grounded answer from the retrieved segments/frames.
"""

import base64
from functools import lru_cache
from pathlib import Path

from openai import OpenAI

from videorag.config import settings
from videorag.models import ChatMessage, FusedResult

MAX_HISTORY_TURNS = 8


@lru_cache(maxsize=1)
def _client() -> OpenAI:
    return OpenAI(api_key=settings.openai_api_key)


def format_timestamp(seconds: float) -> str:
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes}:{secs:02d}"


CONDENSE_SYSTEM = """You rewrite follow-up questions into standalone search queries.

Given the conversation so far and a new user message, output a single search query
that captures what the user is asking for, resolving any references to earlier turns
("that part", "right after that", "the scene you mentioned").

Rules:
- Output ONLY the rewritten query, nothing else.
- If the new message is already self-contained, return it unchanged.
- Keep it short and descriptive of video content (what is said or shown)."""


def condense_query(history: list[ChatMessage], query: str) -> str:
    """Resolve references to earlier turns so retrieval gets a self-contained query."""
    if not history:
        return query

    transcript = "\n".join(
        f"{m.role}: {m.content}" for m in history[-MAX_HISTORY_TURNS:]
    )
    response = _client().chat.completions.create(
        model=settings.chat_model,
        messages=[
            {"role": "system", "content": CONDENSE_SYSTEM},
            {"role": "user", "content": f"Conversation:\n{transcript}\n\nNew message: {query}"},
        ],
        temperature=0,
        max_tokens=100,
    )
    rewritten = (response.choices[0].message.content or "").strip()
    return rewritten or query


ANSWER_SYSTEM = """You are a video analysis assistant. You answer questions about a
specific video using retrieved evidence: transcript segments (what was said) and
sampled video frames (what was shown).

Rules:
- Ground every claim in the provided evidence. Never invent dialogue or events.
- Cite timestamps inline in [m:ss] form whenever you reference a moment.
- If the evidence does not answer the question, say so plainly and describe what the
  retrieved moments do show instead.
- You may use the conversation history to interpret follow-up questions.
- Be concise and specific. Lead with the answer, not a preamble."""


def _encode_frame(frame_path: str) -> str | None:
    path = Path(frame_path)
    if not path.exists():
        return None
    return base64.b64encode(path.read_bytes()).decode("utf-8")


def _build_evidence(results: list[FusedResult]) -> tuple[str, list[dict]]:
    """Returns (text evidence block, image parts for the vision-capable model)."""
    transcript_lines = []
    frame_lines = []
    image_parts: list[dict] = []

    frames_sent = 0
    for r in results:
        stamp = format_timestamp(r.timestamp_sec)
        if r.modality == "transcript":
            transcript_lines.append(f'[{stamp}] "{r.text}"')
        else:
            frame_lines.append(f"[{stamp}] sampled frame")
            if frames_sent < settings.vision_frame_count and r.frame_path:
                encoded = _encode_frame(r.frame_path)
                if encoded:
                    image_parts.append(
                        {
                            "type": "text",
                            "text": f"Frame at [{stamp}]:",
                        }
                    )
                    image_parts.append(
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{encoded}",
                                "detail": "low",
                            },
                        }
                    )
                    frames_sent += 1

    blocks = []
    if transcript_lines:
        blocks.append("Transcript segments (spoken):\n" + "\n".join(transcript_lines))
    if frame_lines:
        blocks.append("Visually matched moments:\n" + "\n".join(frame_lines))
    if not blocks:
        blocks.append("No matching moments were retrieved from this video.")
    return "\n\n".join(blocks), image_parts


def answer(
    query: str,
    results: list[FusedResult],
    history: list[ChatMessage],
    search_query: str | None = None,
) -> str:
    evidence_text, image_parts = _build_evidence(results)

    note = ""
    if search_query and search_query.strip().lower() != query.strip().lower():
        note = f"\n(Interpreted as a search for: {search_query})"

    user_content: list[dict] = [
        {
            "type": "text",
            "text": f"Question: {query}{note}\n\nRetrieved evidence:\n{evidence_text}",
        }
    ]
    user_content.extend(image_parts)

    messages: list[dict] = [{"role": "system", "content": ANSWER_SYSTEM}]
    for m in history[-MAX_HISTORY_TURNS:]:
        messages.append({"role": m.role, "content": m.content})
    messages.append({"role": "user", "content": user_content})

    response = _client().chat.completions.create(
        model=settings.chat_model,
        messages=messages,
        temperature=0.2,
        max_tokens=600,
    )
    return (response.choices[0].message.content or "").strip()
