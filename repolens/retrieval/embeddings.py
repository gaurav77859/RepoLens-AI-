from __future__ import annotations
import hashlib
import math
from typing import Iterable
from ..config import settings


def _hash_embed(text: str, dim: int = 256) -> list[float]:
    """Deterministic fallback embedding — no model needed."""
    v = [0.0] * dim
    for tok in text.lower().split():
        h = int(hashlib.sha256(tok.encode()).hexdigest(), 16)
        v[h % dim] += 1.0
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


class Embedder:
    def __init__(self, backend: str | None = None):
        self.backend = backend or settings.embedding_backend
        self._model = None
        self._openai = None
        if self.backend == "local":
            try:
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
            except Exception:
                self.backend = "none"
        elif self.backend == "openai" and settings.openai_api_key:
            from openai import OpenAI
            self._openai = OpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if self.backend == "local" and self._model is not None:
            return self._model.encode(texts, normalize_embeddings=True).tolist()
        if self.backend == "openai" and self._openai is not None:
            resp = self._openai.embeddings.create(model="text-embedding-3-small", input=texts)
            return [d.embedding for d in resp.data]
        return [_hash_embed(t) for t in texts]

    def embed_one(self, text: str) -> list[float]:
        return self.embed_batch([text])[0]


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    return sum(x * y for x, y in zip(a, b))