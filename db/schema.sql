-- Vector dims are hard-coded to specific models:
--   frame_embeddings.embedding  -> open_clip ViT-B-32 (laion2b_s34b_b79k), 512-dim
--   transcript_segments.embedding -> OpenAI text-embedding-3-small, 1536-dim
-- Changing either model requires a migration + full re-embed.

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS videos (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename     TEXT NOT NULL,
    duration_sec DOUBLE PRECISION,
    status       TEXT NOT NULL DEFAULT 'pending',  -- pending|processing|ready|failed
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Absolute path to the source file, so the player can reload a video after a restart.
ALTER TABLE videos ADD COLUMN IF NOT EXISTS path TEXT;

CREATE TABLE IF NOT EXISTS frame_embeddings (
    id            BIGSERIAL PRIMARY KEY,
    video_id      UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    timestamp_sec DOUBLE PRECISION NOT NULL,
    frame_path    TEXT NOT NULL,
    embedding     VECTOR(512) NOT NULL
);

CREATE TABLE IF NOT EXISTS transcript_segments (
    id            BIGSERIAL PRIMARY KEY,
    video_id      UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    start_sec     DOUBLE PRECISION NOT NULL,
    end_sec       DOUBLE PRECISION NOT NULL,
    text          TEXT NOT NULL,
    embedding     VECTOR(1536) NOT NULL
);

CREATE INDEX IF NOT EXISTS frame_embeddings_hnsw_idx
    ON frame_embeddings USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS transcript_segments_hnsw_idx
    ON transcript_segments USING hnsw (embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS frame_embeddings_video_id_idx ON frame_embeddings (video_id);
CREATE INDEX IF NOT EXISTS transcript_segments_video_id_idx ON transcript_segments (video_id);

-- Chat sessions live in Postgres (not st.session_state) so conversations
-- survive app restarts. A session is scoped to one video, matching retrieval.

CREATE TABLE IF NOT EXISTS chat_sessions (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    video_id   UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    title      TEXT NOT NULL DEFAULT 'New chat',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id         BIGSERIAL PRIMARY KEY,
    session_id UUID NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role       TEXT NOT NULL,  -- user|assistant
    content    TEXT NOT NULL,
    citations  JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS chat_sessions_video_id_idx ON chat_sessions (video_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS chat_messages_session_idx ON chat_messages (session_id, created_at);
