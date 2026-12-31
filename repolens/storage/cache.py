from __future__ import annotations
import json
import sqlite3
import time
from pathlib import Path
from ..config import settings


class Cache:
    def __init__(self, path: str | None = None):
        self.path = path or settings.cache_db
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path, check_same_thread=False)
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS kv (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                expires_at REAL
            )
        """)
        self._conn.commit()

    def get(self, key: str):
        row = self._conn.execute("SELECT value, expires_at FROM kv WHERE key=?", (key,)).fetchone()
        if not row:
            return None
        val, exp = row
        if exp is not None and exp < time.time():
            return None
        try:
            return json.loads(val)
        except Exception:
            return None

    def set(self, key: str, value, ttl_s: float | None = None) -> None:
        exp = (time.time() + ttl_s) if ttl_s else None
        self._conn.execute(
            "INSERT OR REPLACE INTO kv (key, value, expires_at) VALUES (?, ?, ?)",
            (key, json.dumps(value), exp),
        )
        self._conn.commit()