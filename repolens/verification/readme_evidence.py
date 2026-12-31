from __future__ import annotations
import re


def find_feature_lines(readme: str, feature: str) -> list[tuple[int, str]]:
    """Return (line_no, line) pairs where a feature keyword appears."""
    if not readme or not feature:
        return []
    keywords = [w.lower() for w in re.findall(r"[A-Za-z0-9_]+", feature) if len(w) > 2]
    if not keywords:
        return []
    hits: list[tuple[int, str]] = []
    for i, line in enumerate(readme.splitlines(), start=1):
        low = line.lower()
        if any(k in low for k in keywords):
            hits.append((i, line.strip()[:200]))
        if len(hits) >= 3:
            break
    return hits

    ###### CHECK FEATURE FUNCTIONAL IS THAT 