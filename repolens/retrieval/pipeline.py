from __future__ import annotations
from dataclasses import dataclass, field
import httpx
from ..models import RepoCandidate, Requirements
from ..config import settings
from ..github import GitHubClient, search_repos
from .bm25 import rank_bm25
from .embeddings import Embedder, cosine
from .fusion import rrf
from .rerank import Reranker
from .query_gen import generate_queries


@dataclass
class RetrievalResult:
    candidates: dict[int, RepoCandidate] = field(default_factory=dict)
    ranked_ids: list[int] = field(default_factory=list)
    shortlist_ids: list[int] = field(default_factory=list)
    query: str = ""
    queries_used: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def _doc_text(c: RepoCandidate) -> str:
    bits = [c.full_name, c.description or "", c.language or "", " ".join(c.topics)]
    return " ".join(bits)


def _passes_hard_filters(c: RepoCandidate, req: Requirements) -> bool:
    if c.archived:
        return False
    if req.languages:
        langs = {l.lower() for l in req.languages}
        if c.language and c.language.lower() not in langs:
            return False
    if req.exclusions:
        text = (c.description or "") + " " + c.full_name
        for bad in req.exclusions:
            if bad and bad.lower() in text.lower():
                return False
    if req.license_pref and c.license_spdx:
        if req.license_pref.lower() not in c.license_spdx.lower():
            return False
    return True


def retrieve(client: GitHubClient, req: Requirements, *,
             embedder: Embedder | None = None,
             reranker: Reranker | None = None,
             extra_queries: list[str] | None = None) -> RetrievalResult:
    embedder = embedder or Embedder()
    reranker = reranker or Reranker()

    queries = generate_queries(req)
    if extra_queries:
        queries = extra_queries + queries
    queries = queries[: settings.max_queries]

    candidates: dict[int, RepoCandidate] = {}
    errors: list[str] = []
    for q in queries:
        try:
            for c in search_repos(client, q, per_page=settings.search_per_query):
                if c.id not in candidates:
                    candidates[c.id] = c
        except httpx.HTTPError as exc:
            errors.append(str(exc))
        if len(candidates) >= settings.max_candidates:
            break

    # hard filters
    filtered = {rid: c for rid, c in candidates.items() if _passes_hard_filters(c, req)}
    if not filtered:
        filtered = candidates  # don't wipe the pool if filters are too strict

    ids = list(filtered.keys())
    docs = [_doc_text(filtered[i]) for i in ids]
    query_text = " ".join([req.goal] + req.required_features + req.preferred_features)

    # BM25
    bm_ranked = rank_bm25(query_text, docs)
    bm_order = [ids[i] for i, _ in bm_ranked]

    # Embeddings
    try:
        q_emb = embedder.embed_one(query_text)
        d_embs = embedder.embed_batch(docs)
        cos_scores = [cosine(q_emb, d) for d in d_embs]
        emb_order = [ids[i] for i in sorted(range(len(ids)), key=lambda i: -cos_scores[i])]
    except Exception:
        emb_order = []

    fused = rrf([bm_order, emb_order] if emb_order else [bm_order])
    ranked_ids = [i for i, _ in fused]

    # Optional rerank over top-N
    if reranker.enabled:
        short = ranked_ids[: settings.rerank_shortlist]
        pairs = [(rid, _doc_text(filtered[rid])) for rid in short]
        reranked = reranker.rerank(query_text, pairs)
        tail = ranked_ids[settings.rerank_shortlist:]
        ranked_ids = [i for i, _ in reranked] + tail

    return RetrievalResult(
        candidates=filtered,
        ranked_ids=ranked_ids,
        shortlist_ids=ranked_ids[: settings.evidence_shortlist],
        query=query_text,
        queries_used=queries,
        errors=errors,
    )

########### FINAL IMPLEMENT FOR SEARCH TO GET IT 
#- Multi-Query Retrieval
#- Metadata Filtering
#- BM25 (keyword-based search)
#- Embedding Search (semantic search)
#- RRF Fusion and Reranking