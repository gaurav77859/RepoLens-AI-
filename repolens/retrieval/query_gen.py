from __future__ import annotations
from ..config import settings
from ..models import Requirements
from ..github.search import build_query


def generate_queries(req: Requirements) -> list[str]:
    queries: list[str] = []
    base = _keyword_base(req)
    lang = req.languages[0].lower() if req.languages else None
    if base:
        queries.append(build_query(base, language=lang))
        terms = base.split()
        if len(terms) >= 3:
            queries.append(build_query(" ".join(terms[:-1]), language=lang))
    if req.frameworks:
        queries.append(build_query(base + " " + req.frameworks[0], language=lang))
    if req.required_features:
        queries.append(build_query(base + " " + req.required_features[0], language=lang))
    # de-dupe preserving order
    seen: set[str] = set()
    out: list[str] = []
    for q in queries:
        if q and q not in seen:
            seen.add(q)
            out.append(q)
        if len(out) >= settings.max_queries:
            break
    return out


def _keyword_base(req: Requirements) -> str:
    parts = [req.goal] + req.required_features[:2] + req.preferred_features[:1]
    words = " ".join(parts).split()
    stop = {
        "a", "an", "the", "to", "for", "of", "with", "and", "or", "in",
        "on", "that", "is", "it", "find", "me", "please", "recommend",
        "suggest", "show", "search", "looking", "want", "need", "library",
        "libraries", "package", "packages", "framework", "tool", "repo",
        "repository", "using", "supports", "support",
    }
    language_words = {language.lower() for language in req.languages}
    keep = [
        word for word in words
        if word.lower().strip(".,:;") not in stop
        and word.lower().strip(".,:;") not in language_words
    ][:8]
    return " ".join(keep) or "machine learning"

######### MULTIPLE QUERY FOR SINGL USER ADVANCE RAG