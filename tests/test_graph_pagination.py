import importlib

from repolens.models import CIStatus, RepoCandidate
from repolens.retrieval.pipeline import RetrievalResult


class DisabledLLM:
    enabled = False


class FakeGitHubClient:
    def get_json(self, *_args, **_kwargs):
        return {"sha": "test-sha"}


class FakeEvidence:
    def as_prompt_list(self):
        return []


def test_continue_search_uses_next_ranked_results_without_searching_again(
    monkeypatch, tmp_path
):
    build_module = importlib.import_module("repolens.graph.build")
    candidates = {
        repo_id: RepoCandidate(
            id=repo_id,
            full_name=f"owner/repo-{repo_id}",
            html_url=f"https://github.com/owner/repo-{repo_id}",
            language="Python",
        )
        for repo_id in range(1, 7)
    }
    search_calls = 0

    def fake_retrieve(*_args, **_kwargs):
        nonlocal search_calls
        search_calls += 1
        ids = list(candidates)
        return RetrievalResult(
            candidates=candidates,
            ranked_ids=ids,
            shortlist_ids=ids,
            queries_used=["async http language:python"],
        )

    monkeypatch.setattr(build_module, "LLMClient", DisabledLLM)
    monkeypatch.setattr(build_module, "GitHubClient", FakeGitHubClient)
    monkeypatch.setattr(build_module, "retrieve", fake_retrieve)
    monkeypatch.setattr(build_module, "fetch_readme", lambda *_args: (None, None))
    monkeypatch.setattr(build_module, "fetch_manifests", lambda *_args: {})
    monkeypatch.setattr(
        build_module,
        "build_evidence_for_repo",
        lambda *_args: FakeEvidence(),
    )
    def fake_verify(repo, *_args, **_kwargs):
        assert repo.commit_sha == "test-sha"
        return []

    monkeypatch.setattr(build_module, "verify_repository", fake_verify)
    monkeypatch.setattr(build_module, "latest_ci_status", lambda *_args: CIStatus())
    monkeypatch.setattr(
        build_module,
        "explain_result",
        lambda *_args: {"explanation": "", "claims": []},
    )
    monkeypatch.setattr(build_module, "resolve_claims", lambda *_args: [])
    monkeypatch.setattr(build_module.settings, "checkpoint_db", str(tmp_path / "state.sqlite"))
    monkeypatch.setattr(build_module.settings, "embedding_backend", "none")

    graph = build_module.build_graph()
    thread_id = "pagination-test"
    config = {"configurable": {"thread_id": thread_id}}
    query = "find me a python library for async http with retries"
    first_page = graph.invoke(
        {
            "user_input": query,
            "thread_id": thread_id,
            "displayed_ids": [],
            "cursor": 0,
            "continue_search": False,
        },
        config=config,
    )
    next_page = graph.invoke(
        {
            "user_input": query,
            "thread_id": thread_id,
            "displayed_ids": first_page["displayed_ids"],
            "cursor": len(first_page["results"]),
            "continue_search": True,
        },
        config=config,
    )

    assert [r["candidate"]["id"] for r in first_page["results"]] == [1, 2, 3]
    assert [r["candidate"]["id"] for r in next_page["results"]] == [4, 5, 6]
    assert search_calls == 1
