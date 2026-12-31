from repolens.models import RepoCandidate, Requirements
from repolens.verification.evidence_index import build_evidence_for_repo
from repolens.verification.verifier import verify_repository


def test_readme_claims_cite_the_commit_pinned_readme_line():
    commit_sha = "a" * 40
    repo = RepoCandidate(
        id=1,
        full_name="owner/project",
        html_url="https://github.com/owner/project",
        commit_sha=commit_sha,
    )
    readme = "# Project\nAsync HTTP is supported.\nRetries are configurable."
    evidence = build_evidence_for_repo(repo, "README.rst", readme, {})
    requirements = Requirements(required_features=["async http", "retries"])

    results = verify_repository(
        repo,
        requirements,
        evidence,
        readme,
        {},
        readme_path="README.rst",
    )

    assert results[0].claims[0].citations == [
        f"https://github.com/owner/project/blob/{commit_sha}/README.rst#L2"
    ]
    assert results[1].claims[0].citations == [
        f"https://github.com/owner/project/blob/{commit_sha}/README.rst#L3"
    ]
    for verification in results:
        claim = verification.claims[0]
        assert evidence.get(claim.evidence_ids[0]).url == claim.citations[0]


def test_dependency_claim_cites_the_exact_manifest_line():
    commit_sha = "b" * 40
    repo = RepoCandidate(
        id=2,
        full_name="owner/project",
        html_url="https://github.com/owner/project",
        commit_sha=commit_sha,
    )
    manifest = '[project]\ndependencies = [\n    "httpx>=0.27",\n]\n'
    evidence = build_evidence_for_repo(repo, None, None, {"pyproject.toml": manifest})

    result = verify_repository(
        repo,
        Requirements(required_features=["httpx"]),
        evidence,
        None,
        {"pyproject.toml": manifest},
    )[0]

    assert result.claims[0].text == '"httpx>=0.27",'
    assert result.claims[0].citations == [
        f"https://github.com/owner/project/blob/{commit_sha}/pyproject.toml#L3"
    ]
