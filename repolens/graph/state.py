from __future__ import annotations
from typing import TypedDict, Any


class RepoLensState(TypedDict, total=False):
    user_input: str
    thread_id: str
    intent: str
    requirements: dict
    queries: list[str]
    candidate_ids: list[int]
    ranked_ids: list[int]
    shortlist_ids: list[int]
    displayed_ids: list[int]
    cursor: int
    continue_search: bool
    results: list[dict]
    error: str | None
    progress: list[str]

    # Store repository data between nodes
    _candidates: dict[str, dict[str, Any]]