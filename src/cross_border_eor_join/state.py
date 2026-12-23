from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS seen_triggers (
    domain TEXT NOT NULL,
    target_country TEXT NOT NULL,
    company_name TEXT,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    PRIMARY KEY (domain, target_country)
);
"""


class SeenCache:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path)
        self._conn.execute(SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "SeenCache":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def has(self, domain: str, target_country: str) -> bool:
        row = self._conn.execute(
            "SELECT 1 FROM seen_triggers WHERE domain = ? AND target_country = ?",
            (domain.lower(), target_country.upper()),
        ).fetchone()
        return row is not None

    def remember(self, domain: str, target_country: str, company_name: str = "") -> str:
        now = _utcnow()
        existing = self._conn.execute(
            "SELECT first_seen_at FROM seen_triggers WHERE domain = ? AND target_country = ?",
            (domain.lower(), target_country.upper()),
        ).fetchone()
        if existing:
            self._conn.execute(
                "UPDATE seen_triggers SET last_seen_at = ?, company_name = ? WHERE domain = ? AND target_country = ?",
                (now, company_name, domain.lower(), target_country.upper()),
            )
            self._conn.commit()
            return str(existing[0])
        self._conn.execute(
            """
            INSERT INTO seen_triggers (domain, target_country, company_name, first_seen_at, last_seen_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (domain.lower(), target_country.upper(), company_name, now, now),
        )
        self._conn.commit()
        return now

    def reset(self) -> None:
        self._conn.execute("DELETE FROM seen_triggers")
        self._conn.commit()


def _utcnow() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
