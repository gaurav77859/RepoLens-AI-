from __future__ import annotations


def rrf(rank_lists: list[list[int]], k: int = 60) -> list[tuple[int, float]]:
    """Reciprocal Rank Fusion over multiple ranked lists of item ids."""
    scores: dict[int, float] = {}
    for ranks in rank_lists:
        for i, item in enumerate(ranks):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + i + 1)
    return sorted(scores.items(), key=lambda x: -x[1])