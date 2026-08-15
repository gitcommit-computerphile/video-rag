"""Shared open_clip model loader, used by both ingestion (frame embedding) and
search (query embedding via the text tower) so the model is loaded once per process
and both sides stay in the same embedding space."""

from functools import lru_cache

import numpy as np
import open_clip
import torch
from PIL import Image

from videorag.config import settings


@lru_cache(maxsize=1)
def _load():
    model, _, preprocess = open_clip.create_model_and_transforms(
        settings.clip_model_name, pretrained=settings.clip_pretrained
    )
    tokenizer = open_clip.get_tokenizer(settings.clip_model_name)
    model.eval()
    return model, preprocess, tokenizer


def encode_images(images: list[Image.Image]) -> np.ndarray:
    model, preprocess, _ = _load()
    batch = torch.stack([preprocess(img) for img in images])
    with torch.no_grad():
        features = model.encode_image(batch)
        features = features / features.norm(dim=-1, keepdim=True)
    return features.numpy()


def encode_text(text: str) -> np.ndarray:
    model, _, tokenizer = _load()
    tokens = tokenizer([text])
    with torch.no_grad():
        features = model.encode_text(tokens)
        features = features / features.norm(dim=-1, keepdim=True)
    return features.numpy()[0]
