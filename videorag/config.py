from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    openai_api_key: str
    database_url: str = "postgresql://videorag:videorag@localhost:5433/videorag"

    frame_interval_sec: float = 3.0
    clip_model_name: str = "ViT-B-32"
    clip_pretrained: str = "laion2b_s34b_b79k"
    whisper_model: str = "whisper-1"
    text_embed_model: str = "text-embedding-3-small"

    chat_model: str = "gpt-4o-mini"
    # Top-N matched frames sent to the vision model so it can describe what is
    # shown, not just what was said. Set to 0 to disable (cheaper, text-only).
    vision_frame_count: int = 3
    retrieval_top_k: int = 6

    max_video_duration_sec: float = 3600.0  # 60 min soft cap for v1


settings = Settings()
