from __future__ import annotations
import time
import httpx
from typing import Any
from ..config import settings


class GitHubClient:
    BASE = "https://api.github.com"

    def __init__(self, token: str | None = None, timeout: float | None = None):
        self.token = token if token is not None else settings.github_token
        self.timeout = timeout or settings.http_timeout_s
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        self._client = httpx.Client(base_url=self.BASE, headers=headers, timeout=self.timeout)

    def get(self, path: str, params: dict | None = None, max_retries: int | None = None) -> httpx.Response:
        retries = max_retries if max_retries is not None else settings.http_max_retries
        last_exc: Exception | None = None
        for attempt in range(retries + 1):
            try:
                r = self._client.get(path, params=params)
                if r.status_code in (403, 429):
                    wait = self._rate_limit_wait(r)
                    if attempt < retries and wait is not None:
                        time.sleep(min(wait, 60))
                        continue
                if r.status_code >= 500 and attempt < retries:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                return r
            except httpx.HTTPError as e:
                last_exc = e
                if attempt < retries:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                raise
        if last_exc:
            raise last_exc
        return r  # type: ignore

    def _rate_limit_wait(self, r: httpx.Response) -> float | None:
        ra = r.headers.get("Retry-After")
        if ra:
            try:
                return float(ra)
            except ValueError:
                pass
        reset = r.headers.get("X-RateLimit-Reset")
        if reset:
            try:
                return max(0.0, float(reset) - time.time())
            except ValueError:
                pass
        return None

    def get_json(self, path: str, params: dict | None = None) -> Any:
        r = self.get(path, params=params)
        r.raise_for_status()
        return r.json()

    def close(self) -> None:
        self._client.close()
        ####### for git api and to git api given to user it is general code not ml and ai
        ##### and it is api data in json 