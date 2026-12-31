from __future__ import annotations
from ..config import settings


class Reranker:
    def __init__(self, enabled: bool | None = None):
        self.enabled = enabled if enabled is not None else settings.rerank_enabled
        self._model = None
        if self.enabled:
            try:
                from sentence_transformers import CrossEncoder
                self._model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
            except Exception:
                self.enabled = False

    def score(self, query: str, docs: list[str]) -> list[float]:
        if not self.enabled or self._model is None or not docs:
            return [0.0] * len(docs)
        return [float(s) for s in self._model.predict([(query, d) for d in docs])]

    def rerank(self, query: str, items: list[tuple[int, str]]) -> list[tuple[int, float]]:
        if not items:
            return []
        scores = self.score(query, [t for _, t in items])
        paired = sorted(zip([i for i, _ in items], scores), key=lambda x: -x[1])
        return paired