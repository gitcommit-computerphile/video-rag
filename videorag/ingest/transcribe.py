from functools import lru_cache

from openai import OpenAI

from videorag.config import settings
from videorag.models import TranscriptSegment


@lru_cache(maxsize=1)
def _client() -> OpenAI:
    return OpenAI(api_key=settings.openai_api_key)


def transcribe_audio(audio_path: str) -> list[TranscriptSegment]:
    with open(audio_path, "rb") as f:
        response = _client().audio.transcriptions.create(
            model=settings.whisper_model,
            file=f,
            response_format="verbose_json",
            timestamp_granularities=["segment"],
        )
    return [
        TranscriptSegment(start_sec=seg.start, end_sec=seg.end, text=seg.text.strip())
        for seg in response.segments
    ]
