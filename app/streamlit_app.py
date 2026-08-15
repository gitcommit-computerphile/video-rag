import re
import uuid
from pathlib import Path

import streamlit as st
from style import CSS

from videorag.chat import store
from videorag.chat.agent import format_timestamp
from videorag.chat.qa import ask
from videorag.ingest.pipeline import ingest_video

UPLOAD_DIR = Path(__file__).resolve().parents[1] / "data" / "uploads"
MAX_CHIPS = 5
# Uploads are saved as "<uuid>_<original name>" to avoid collisions; don't show that.
UUID_PREFIX = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}_", re.I
)
SUGGESTIONS = [
    "What is this video about?",
    "Summarise the main moments",
    "Where does someone appear on screen?",
    "What is said at the start?",
]

st.set_page_config(page_title="Video RAG", page_icon="🎬", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)

for key, default in {
    "video_id": None,
    "session_id": None,
    "seek_to": 0.0,
    "pending": None,
}.items():
    st.session_state.setdefault(key, default)


def select_video(video_id: str) -> None:
    st.session_state.video_id = video_id
    st.session_state.session_id = None
    st.session_state.seek_to = 0.0
    st.session_state.pending = None


def ensure_session() -> str:
    if st.session_state.session_id is None:
        st.session_state.session_id = store.create_session(st.session_state.video_id).id
    return st.session_state.session_id


def display_name(filename: str) -> str:
    return UUID_PREFIX.sub("", filename)


def build_labels(videos) -> dict[str, str]:
    """Unique label per video. Streamlit's selectbox resolves options by their
    rendered label, so duplicates (same file uploaded twice) would make it select
    the wrong video and silently reset the session on every rerun."""
    seen: dict[str, int] = {}
    labels: dict[str, str] = {}
    for v in videos:
        base = display_name(v.filename)
        seen[base] = seen.get(base, 0) + 1
        labels[v.id] = base if seen[base] == 1 else f"{base}  ({seen[base]})"
    return labels


def resolve_path(video) -> str | None:
    if video.path and Path(video.path).exists():
        return video.path
    fallback = UPLOAD_DIR / video.filename  # rows created before `path` existed
    return str(fallback) if fallback.exists() else None


# --------------------------------------------------------------------- sidebar

with st.sidebar:
    st.markdown(
        '<div class="vr-brand"><div class="vr-brand-mark">▶</div>Video RAG</div>'
        '<div class="vr-tagline">Ask a question, jump to the frame.</div>',
        unsafe_allow_html=True,
    )

    videos = store.list_videos()

    with st.expander("Add a video", expanded=not videos):
        uploaded = st.file_uploader(
            "Upload", type=["mp4"], label_visibility="collapsed"
        )
        if uploaded is not None:
            if st.button("Process video", type="primary", use_container_width=True):
                UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
                saved = UPLOAD_DIR / f"{uuid.uuid4()}_{uploaded.name}"
                saved.write_bytes(uploaded.getvalue())
                with st.status("Processing…", expanded=True) as status:
                    try:
                        new_id = ingest_video(str(saved), on_progress=status.write)
                        status.update(label="Ready", state="complete")
                    except Exception as exc:  # surface, don't swallow
                        status.update(label=f"Failed: {exc}", state="error")
                        raise
                select_video(new_id)
                st.rerun()

    if videos:
        ids = [v.id for v in videos]
        if st.session_state.video_id not in ids:
            select_video(ids[0])
        labels = build_labels(videos)

        st.markdown('<div class="vr-section">Video</div>', unsafe_allow_html=True)
        chosen = st.selectbox(
            "Video",
            ids,
            index=ids.index(st.session_state.video_id),
            format_func=lambda i: labels[i],
            label_visibility="collapsed",
            key="video_picker",
        )
        if chosen != st.session_state.video_id:
            select_video(chosen)
            st.rerun()

        st.markdown('<div class="vr-section">Chats</div>', unsafe_allow_html=True)
        if st.button("＋  New chat", type="primary", use_container_width=True):
            st.session_state.session_id = store.create_session(chosen).id
            st.session_state.seek_to = 0.0
            st.rerun()

        sessions = store.list_sessions(chosen)
        if st.session_state.session_id is None and sessions:
            st.session_state.session_id = sessions[0].id

        for s in sessions:
            active = s.id == st.session_state.session_id
            row, delete_col = st.columns([6, 1], gap="small")
            with row:
                if st.button(
                    ("●  " if active else "○  ") + s.title,
                    key=f"sess_{s.id}",
                    use_container_width=True,
                ):
                    st.session_state.session_id = s.id
                    st.session_state.seek_to = 0.0
                    st.rerun()
            with delete_col:
                if st.button("✕", key=f"del_{s.id}", help="Delete chat"):
                    store.delete_session(s.id)
                    if st.session_state.session_id == s.id:
                        st.session_state.session_id = None
                    st.rerun()

        if not sessions:
            st.caption("No chats yet — ask a question to start one.")

        with st.expander("Manage library"):
            st.caption(f"Remove **{labels[chosen]}** and everything indexed from it, including its chats.")
            confirm = st.checkbox("I'm sure", key=f"confirm_{chosen}")
            if st.button("Remove video", disabled=not confirm, use_container_width=True):
                store.delete_video(chosen)
                st.session_state.video_id = None
                st.session_state.session_id = None
                st.rerun()

# ------------------------------------------------------------------------ main

if not videos:
    st.markdown(
        '<div class="vr-empty">'
        '<div class="vr-empty-title">No videos indexed yet</div>'
        '<div class="vr-empty-body">Upload an MP4 from the sidebar to build a '
        "searchable index of its transcript and frames.</div>"
        "</div>",
        unsafe_allow_html=True,
    )
    st.stop()

video = store.get_video(st.session_state.video_id)
video_path = resolve_path(video)

duration = format_timestamp(video.duration_sec) if video.duration_sec else "—"
st.markdown(
    f'<div class="vr-header"><div class="vr-title">{display_name(video.filename)}</div>'
    f'<div class="vr-meta">{duration} · indexed transcript + frames'
    f'<span class="vr-pill">Showing {format_timestamp(st.session_state.seek_to)}</span>'
    "</div></div>",
    unsafe_allow_html=True,
)

if video_path is None:
    st.error(
        "The source file for this video is missing from disk, so it can't be played. "
        "Search still works, but re-upload it to restore playback."
    )
else:
    st.video(video_path, start_time=int(st.session_state.seek_to))

messages = store.get_messages(st.session_state.session_id) if st.session_state.session_id else []


def render_citations(citations: list[dict], key_prefix: str) -> None:
    chips = citations[:MAX_CHIPS]
    if not chips:
        return
    st.markdown('<div class="vr-cite-label">Jump to</div>', unsafe_allow_html=True)
    for col, (i, c) in zip(st.columns(len(chips)), enumerate(chips)):
        with col:
            icon = "🖼" if c["modality"] == "frame" else "💬"
            tip = c.get("text") or "Visual match"
            if st.button(
                f"{icon} {format_timestamp(c['timestamp_sec'])}",
                key=f"{key_prefix}_{i}",
                help=tip,
                use_container_width=True,
            ):
                st.session_state.seek_to = c["timestamp_sec"]
                st.rerun()


for idx, message in enumerate(messages):
    with st.chat_message(message.role, avatar="🧑" if message.role == "user" else "🎬"):
        st.markdown(message.content)
        if message.role == "assistant":
            render_citations(message.citations, f"cite_{st.session_state.session_id}_{idx}")

if not messages and st.session_state.pending is None:
    st.markdown('<div class="vr-cite-label">Try asking</div>', unsafe_allow_html=True)
    st.markdown('<div class="vr-suggest">', unsafe_allow_html=True)
    for col, suggestion in zip(st.columns(2), SUGGESTIONS[:2]):
        with col:
            if st.button(suggestion, key=f"sug_{suggestion}", use_container_width=True):
                ensure_session()
                st.session_state.pending = suggestion
                st.rerun()
    for col, suggestion in zip(st.columns(2), SUGGESTIONS[2:]):
        with col:
            if st.button(suggestion, key=f"sug_{suggestion}", use_container_width=True):
                ensure_session()
                st.session_state.pending = suggestion
                st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

# Disabled while a turn is in flight: a new submission restarts the Streamlit
# script, which would kill the running turn before its messages are persisted.
prompt = st.chat_input(
    "Ask about this video…", disabled=st.session_state.pending is not None
)
if prompt:
    ensure_session()
    st.session_state.pending = prompt
    st.rerun()

if st.session_state.pending:
    question = st.session_state.pending
    with st.chat_message("user", avatar="🧑"):
        st.markdown(question)
    with st.chat_message("assistant", avatar="🎬"):
        with st.status("Thinking…", expanded=False) as status:
            try:
                _, fused = ask(
                    st.session_state.session_id,
                    st.session_state.video_id,
                    question,
                    on_progress=lambda step: status.update(label=step),
                )
                status.update(label="Done", state="complete")
            except Exception as exc:
                status.update(label=f"Failed: {exc}", state="error")
                st.session_state.pending = None
                raise
    st.session_state.pending = None
    if fused:
        st.session_state.seek_to = fused[0].timestamp_sec
    st.rerun()
