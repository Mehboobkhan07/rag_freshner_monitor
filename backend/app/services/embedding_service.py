import hashlib
import math
import re
from functools import lru_cache

from app.config import settings
from app.utils.logger import get_logger


logger = get_logger(__name__)
FALLBACK_DIMENSIONS = 384


@lru_cache(maxsize=1)
def _load_sentence_transformer():
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        return None

    try:
        return SentenceTransformer(settings.embedding_model)
    except Exception as exc:  # pragma: no cover - depends on local model cache/network
        logger.warning("Falling back to local hash embeddings: %s", exc)
        return None


def _hash_embedding(text: str, dimensions: int = FALLBACK_DIMENSIONS) -> list[float]:
    vector = [0.0] * dimensions
    words = re.findall(r"[a-zA-Z0-9-]+", text.lower())
    if not words:
        return vector

    for word in words:
        digest = hashlib.sha256(word.encode("utf-8")).hexdigest()
        index = int(digest[:8], 16) % dimensions
        sign = 1.0 if int(digest[8:10], 16) % 2 == 0 else -1.0
        vector[index] += sign

    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def embed_text(text: str) -> list[float]:
    model = _load_sentence_transformer()
    if model is None:
        return _hash_embedding(text)
    embedding = model.encode(text, normalize_embeddings=True)
    return [float(value) for value in embedding.tolist()]


def embed_chunks(chunks: list[str]) -> list[list[float]]:
    model = _load_sentence_transformer()
    if model is None:
        return [_hash_embedding(chunk) for chunk in chunks]
    embeddings = model.encode(chunks, normalize_embeddings=True)
    return [[float(value) for value in embedding.tolist()] for embedding in embeddings]

