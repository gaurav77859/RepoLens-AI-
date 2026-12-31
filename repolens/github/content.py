from __future__ import annotations
import httpx
from ..config import settings

RAW = "https://raw.githubusercontent.com"

_MANIFEST_PATHS = [
    "pyproject.toml", "requirements.txt", "setup.py", "setup.cfg",
    "package.json", "Cargo.toml", "go.mod",
]
_README_PATHS = ["README.md", "README.rst", "README.txt", "README"]


def fetch_raw(owner: str, repo: str, ref: str, path: str, timeout: float | None = None) -> str | None:
    url = f"{RAW}/{owner}/{repo}/{ref}/{path}"
    try:
        r = httpx.get(url, timeout=timeout or settings.http_timeout_s, follow_redirects=True)
        if r.status_code == 200:
            return r.text
    except httpx.HTTPError:
        return None
    return None


def fetch_readme(owner: str, repo: str, ref: str) -> tuple[str | None, str | None]:
    for p in _README_PATHS:
        txt = fetch_raw(owner, repo, ref, p)
        if txt:
            return p, txt[: settings.readme_max_chars]
    return None, None


def fetch_manifests(owner: str, repo: str, ref: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in _MANIFEST_PATHS:
        txt = fetch_raw(owner, repo, ref, p)
        if txt:
            out[p] = txt[:4000]
    return out


def fetch_file(owner: str, repo: str, ref: str, path: str, max_chars: int = 4000) -> str | None:
    txt = fetch_raw(owner, repo, ref, path)
    return txt[:max_chars] if txt else None

################# RETRIVE ACTUEL FILE INSIDE THAT REPO