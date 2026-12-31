
from __future__ import annotations
import uuid
import sqlite3
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver
from ..config import settings
from ..github import GitHubClient, fetch_readme, fetch_manifests
from ..models import RepoCandidate, Requirements, RankedResult, FeatureVerification
from ..retrieval.pipeline import retrieve
from ..verification import build_evidence_for_repo, verify_repository
from ..github.actions import latest_ci_status
from ..llm.client import LLMClient
from ..llm.node import classify_intent, extract_requirements, explain_result
from ..llm.guard import resolve_claims
from ..guardrails.scope import is_off_topic, has_injection_attempt
from .state import RepoLensState


def _serialize_result(r: RankedResult) -> dict:
    return r.model_dump(mode="json")


def build_graph():
    llm = LLMClient()
    gh = GitHubClient()

    from ..retrieval.embeddings import Embedder
    from ..retrieval.rerank import Reranker

    embedder = Embedder()
    reranker = Reranker()

    def scope_guard(state: RepoLensState) -> RepoLensState:
        ui = state.get("user_input", "").strip()

        # Reset previous execution state
        state["error"] = None
        state["results"] = []
        state["progress"] = ["scope_guard"]

        if state.get("continue_search"):
            state["intent"] = "REPO_SEARCH"
            return state

        print("User input:", repr(ui))

        if has_injection_attempt(ui):
            state["intent"] = "OFF_TOPIC"
            state["error"] = "Instruction-like content detected."
            print("Blocked by injection guard")
            return state

        if is_off_topic(ui):
            state["intent"] = "OFF_TOPIC"
            print("Blocked by scope guard")
            return state

        state["intent"] = classify_intent(llm, ui)

        print("Classified intent:", state["intent"])

        return state


    def route_after_guard(state: RepoLensState) -> str:
        if state.get("continue_search"):
            return "more"
        return "refuse" if state.get("intent") == "OFF_TOPIC" else "extract"

    def refuse(state: RepoLensState) -> RepoLensState:
        state["results"] = []

        state["error"] = state.get("error") or (
            "Out of scope. I only help discover "
            "and verify public GitHub repositories."
        )

        return state

    def extract(state: RepoLensState) -> RepoLensState:
        req = extract_requirements(llm, state["user_input"])

        state["requirements"] = req.model_dump()

        state["progress"] = state.get("progress", []) + [
            "requirements_extracted"
        ]

        return state

    def search_and_rank(state: RepoLensState) -> RepoLensState:
        req = Requirements(**state["requirements"])

        res = retrieve(
            gh,
            req,
            embedder=embedder,
            reranker=reranker
        )

        state["queries"] = res.queries_used
        state["candidate_ids"] = list(res.candidates.keys())
        state["ranked_ids"] = res.ranked_ids
        state["shortlist_ids"] = res.shortlist_ids

        state["progress"] = state.get("progress", []) + [
            "retrieved_and_ranked"
        ]
        if not res.candidates:
            if res.errors:
                state["error"] = "GitHub search failed: " + "; ".join(res.errors[:2])
            else:
                searched = ", ".join(res.queries_used)
                state["error"] = (
                    "No repositories matched the generated searches"
                    + (f": {searched}" if searched else ".")
                    + " Try a broader query."
                )

        # Store candidates for the next node
        state["_candidates"] = {
            str(rid): c.model_dump()
            for rid, c in res.candidates.items()
        }  # type: ignore

        return state

    def verify_and_explain(state: RepoLensState) -> RepoLensState:
        req = Requirements(**state["requirements"])

        cands = state.get("_candidates", {})  # type: ignore

        shortlist = (
            state.get("shortlist_ids", [])[:3]
            if state.get("cursor", 0) == 0
            else state.get("ranked_ids", [])[
                state.get("cursor", 3):
                state.get("cursor", 3) + 3
            ]
        )

        results: list[RankedResult] = []

        for rid in shortlist:
            raw = cands.get(str(rid))

            if not raw:
                continue

            repo = RepoCandidate(**raw)

            # Resolve head SHA
            try:
                branch = gh.get_json(
                    f"/repos/{repo.full_name}/commits/{repo.default_branch}"
                )

                repo.commit_sha = branch.get("sha")

            except Exception:
                repo.commit_sha = None

            owner, name = repo.full_name.split("/", 1)

            readme_path, readme_text = fetch_readme(
                owner,
                name,
                repo.commit_sha or repo.default_branch
            )

            manifests = fetch_manifests(
                owner,
                name,
                repo.commit_sha or repo.default_branch
            )

            evidence = build_evidence_for_repo(
                repo,
                readme_path,
                readme_text,
                manifests
            )

            verifs = verify_repository(
                repo,
                req,
                evidence,
                readme_text,
                manifests,
                readme_path=readme_path,
            )

            ci = latest_ci_status(
                gh,
                repo.full_name,
                repo.default_branch,
                repo.commit_sha
            )

            exp_data = explain_result(
                llm,
                req,
                repo,
                evidence.as_prompt_list()
            )

            claims = resolve_claims(
                exp_data.get("claims", []),
                evidence
            )

            explanation = (
                exp_data.get("explanation", "")
                or (repo.description or "")
            )

            missing = [
                v.feature
                for v in verifs
                if v.status == "static_evidence_not_found"
            ]

            unknown = []

            results.append(
                RankedResult(
                    candidate=repo,
                    final_score=0.0,
                    verification=verifs,
                    ci=ci,
                    explanation=explanation,
                    missing=missing,
                    unknown=unknown,
                )
            )

        state["results"] = [
            _serialize_result(r) for r in results
        ]

        state["displayed_ids"] = state.get("displayed_ids", []) + [
            r.candidate.id for r in results
        ]

        state["progress"] = state.get("progress", []) + [
            "verified_and_explained"
        ]

        return state

    def done(state: RepoLensState) -> RepoLensState:
        return state

    # Initialize graph
    g = StateGraph(RepoLensState)

    # Add nodes
    g.add_node("scope_guard", scope_guard)
    g.add_node("refuse", refuse)
    g.add_node("extract", extract)
    g.add_node("search", search_and_rank)
    g.add_node("verify", verify_and_explain)
    g.add_node("done", done)

    # Set entry point
    g.set_entry_point("scope_guard")

    # Conditional routing
    g.add_conditional_edges(
        "scope_guard",
        route_after_guard,
        {
            "refuse": "refuse",
            "extract": "extract",
            "more": "verify",
        }
    )

    # Add edges
    g.add_edge("refuse", END)
    g.add_edge("extract", "search")
    g.add_edge("search", "verify")
    g.add_edge("verify", "done")
    g.add_edge("done", END)

    # Correct SQLite checkpointer initialization
    conn = sqlite3.connect(
        settings.checkpoint_db,
        check_same_thread=False
    )

    saver = SqliteSaver(conn)

    # Compile graph with persistent memory
    return g.compile(checkpointer=saver)
