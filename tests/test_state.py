from __future__ import annotations

from pathlib import Path

from cross_border_eor_join.state import SeenCache


def test_sqlite_dedup_round_trip(tmp_path: Path) -> None:
    db = tmp_path / "seen.db"
    with SeenCache(db) as cache:
        assert cache.has("acme.example", "DE") is False
        first = cache.remember("Acme.Example", "de", "Acme")
        assert cache.has("acme.example", "DE") is True
        again = cache.remember("acme.example", "DE", "Acme")
        assert again == first
        cache.remember("acme.example", "NL", "Acme")
        assert cache.has("acme.example", "NL") is True
        cache.reset()
        assert cache.has("acme.example", "DE") is False
