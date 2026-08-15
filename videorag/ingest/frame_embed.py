import numpy as np
from PIL import Image

from videorag.clip_model import encode_images

BATCH_SIZE = 32


def embed_frames(frame_paths: list[str]) -> np.ndarray:
    if not frame_paths:
        return np.empty((0, 512), dtype=np.float32)
    all_embeddings = []
    for i in range(0, len(frame_paths), BATCH_SIZE):
        batch_paths = frame_paths[i:i + BATCH_SIZE]
        images = [Image.open(p).convert("RGB") for p in batch_paths]
        all_embeddings.append(encode_images(images))
    return np.concatenate(all_embeddings, axis=0)
