from __future__ import annotations
import math

def precision_at_k(ranked: list[int], relevant: set[int], k: int) -> float:
    top = ranked[:k]
    return sum(1 for r in top if r in relevant) / max(1, k)

def ndcg_at_k(ranked: list[int], relevant: set[int], k: int) -> float:
    dcg = sum(1.0 / math.log2(i + 2) for i, r in enumerate(ranked[:k]) if r in relevant)
    ideal = sum(1.0 / math.log2(i + 2) for i in range(min(k, len(relevant))))
    return dcg / ideal if ideal else 0.0

def citation_correctness(claims: list[dict], evidence_urls: set[str]) -> float:
    if not claims:
        return 1.0
    good = 0
    for c in claims:
        urls = c.get("citations", [])
        if not urls:
            continue
        if all(u in evidence_urls for u in urls):
            good += 1
    return good / len(claims)