from __future__ import annotations
from ..models import Evidence, RepoCandidate


class EvidenceIndex:
    """Maps evidence_id -> Evidence. URLs live here, never emitted by the LLM."""

    def __init__(self, repo: RepoCandidate):
        self.repo = repo
        self._by_id: dict[str, Evidence] = {}
        self._counter = 0

    def add(self, *, kind: str, path: str, url: str, snippet: str = "",
            line_start: int | None = None, line_end: int | None = None) -> str:
        self._counter += 1
        eid = f"e{self._counter}"
        self._by_id[eid] = Evidence(
            evidence_id=eid, kind=kind, path=path, url=url,
            snippet=snippet[:400], line_start=line_start, line_end=line_end,
        )
        return eid

    def get(self, eid: str) -> Evidence | None:
        return self._by_id.get(eid)

    def as_prompt_list(self, max_items: int = 20) -> list[dict]:
        items = list(self._by_id.values())[:max_items]
        return [{"evidence_id": e.evidence_id, "path": e.path, "snippet": e.snippet} for e in items]

    def __len__(self) -> int:
        return len(self._by_id)


def build_evidence_for_repo(
    repo: RepoCandidate,
    readme_path: str | None,
    readme_text: str | None,
    manifests: dict[str, str],
) -> EvidenceIndex:
    idx = EvidenceIndex(repo)
    sha = repo.commit_sha or repo.default_branch
    base = f"https://github.com/{repo.full_name}/blob/{sha}"
    raw_base = f"https://raw.githubusercontent.com/{repo.full_name}/{sha}"

    if readme_path and readme_text:
        for i, line in enumerate(readme_text.splitlines(), start=1):
            low = line.strip().lower()
            if low.startswith("#") or "install" in low or "usage" in low or "example" in low:
                idx.add(kind="readme", path=readme_path,
                        url=f"{base}/{readme_path}#L{i}",
                        snippet=line.strip()[:300], line_start=i, line_end=i)

    for path, text in manifests.items():
        first_lines = "\n".join(text.splitlines()[:40])
        idx.add(kind="manifest", path=path,
                url=f"{base}/{path}",
                snippet=first_lines[:400], line_start=1, line_end=min(40, len(text.splitlines())))

    return idx

############ FIND FOR REDIMI+EVEDINCE(LIKE DEPENDENCY AND USER AND INSATALLATION)
##### REP RECOMEND BASED ON THAT 