from functools import lru_cache

import numpy as np
from openai import OpenAI

from videorag.config import settings

BATCH_SIZE = 100


@lru_cache(maxsize=1)
def _client() -> OpenAI:
    return OpenAI(api_key=settings.openai_api_key)


def embed_texts(texts: list[str]) -> np.ndarray:
    if not texts:
        return np.empty((0, 1536), dtype=np.float32)
    all_embeddings: list[list[float]] = []
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i:i + BATCH_SIZE]
        response = _client().embeddings.create(model=settings.text_embed_model, input=batch)
        all_embeddings.extend(item.embedding for item in response.data)
    return np.array(all_embeddings, dtype=np.float32)


def embed_text(text: str) -> np.ndarray:
    return embed_texts([text])[0]
