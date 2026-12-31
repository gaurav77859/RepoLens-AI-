from __future__ import annotations
import re
from datetime import datetime, timezone
from ..models import RepoCandidate
from .client import GitHubClient

# Qualifier allowlist — anything else the LLM emits gets stripped.
_ALLOWED_QUALIFIERS = {
    "language", "stars", "forks", "pushed", "created", "topic",
    "license", "archived", "fork", "in", "is", "user", "org",
}
_QUAL_RE = re.compile(r"(\w+):(\S+)")


def sanitize_query(q: str) -> str:
    def repl(m: re.Match) -> str:
        key = m.group(1).lower()
        return m.group(0) if key in _ALLOWED_QUALIFIERS else ""
    cleaned = _QUAL_RE.sub(repl, q)
    cleaned = " ".join(cleaned.split())
    if "is:public" not in cleaned:
        cleaned = (cleaned + " is:public").strip()
    if "fork:false" not in cleaned and "fork:true" not in cleaned:
        cleaned = (cleaned + " fork:false").strip()
    return cleaned


def build_query(base: str, *, language: str | None = None, min_stars: int | None = None,
                pushed_after: datetime | None = None) -> str:
    parts = [base]
    if language:
        parts.append(f"language:{language}")
    if min_stars:
        parts.append(f"stars:>={min_stars}")
    if pushed_after:
        parts.append(f"pushed:>={pushed_after.date().isoformat()}")
    return sanitize_query(" ".join(parts))


def search_repos(client: GitHubClient, query: str, per_page: int = 15) -> list[RepoCandidate]:
    r = client.get("/search/repositories", params={
        "q": query, "sort": "stars", "order": "desc", "per_page": per_page,
    })
    r.raise_for_status()
    items = r.json().get("items", [])
    out: list[RepoCandidate] = []
    for it in items:
        lic = (it.get("license") or {}).get("spdx_id") or None
        pushed = it.get("pushed_at")
        out.append(RepoCandidate(
            id=it["id"],
            full_name=it["full_name"],
            html_url=it["html_url"],
            description=it.get("description"),
            stars=it.get("stargazers_count", 0),
            forks=it.get("forks_count", 0),
            language=it.get("language"),
            license_spdx=lic,
            archived=bool(it.get("archived")),
            fork=bool(it.get("fork")),
            pushed_at=_parse_dt(pushed),
            default_branch=it.get("default_branch") or "main",
            topics=it.get("topics") or [],
            commit_sha=None,
        ))
    return out


def _parse_dt(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None

        ###### for using search filter repo