from __future__ import annotations
from rank_bm25 import BM25Okapi


def rank_bm25(query: str, docs: list[str]) -> list[tuple[int, float]]:
    if not docs:
        return []
    tokenized = [d.lower().split() for d in docs]
    bm25 = BM25Okapi(tokenized)
    scores = bm25.get_scores(query.lower().split())
    return sorted(((i, float(s)) for i, s in enumerate(scores)), key=lambda x: -x[1])