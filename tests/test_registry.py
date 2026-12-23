from __future__ import annotations

from cross_border_eor_join.models import ENTITY_EXISTS, ENTITY_MANUAL, ENTITY_NO_LOCAL
from cross_border_eor_join.registry import (
    FallbackRegistryChecker,
    FixtureRegistryChecker,
    build_registry_checker,
    classify_opencorporates_payload,
)


def test_fallback_flags_manual_check() -> None:
    result = FallbackRegistryChecker().check("Northwind Analytics", "northwindanalytics.example", "DE")
    assert result.status == ENTITY_MANUAL
    assert result.source == "fallback"


def test_build_checker_without_key_uses_fallback(monkeypatch) -> None:
    monkeypatch.delenv("OPENCORPORATES_API_KEY", raising=False)
    checker = build_registry_checker()
    result = checker.check("Helio Payments", "heliopayments.example", "NL")
    assert result.status == ENTITY_MANUAL


def test_classify_entity_exists() -> None:
    payload = {
        "results": {
            "companies": [
                {
                    "company": {
                        "name": "Helio Payments Inc.",
                        "jurisdiction_code": "us_de",
                        "company_number": "0000001",
                        "inactive": False,
                        "current_status": "Active",
                        "opencorporates_url": "https://opencorporates.com/companies/us_de/0000001",
                    }
                }
            ]
        }
    }
    result = classify_opencorporates_payload(payload, "Helio Payments", "heliopayments.example", "US")
    assert result.status == ENTITY_EXISTS
    assert result.matched_name == "Helio Payments Inc."


def test_classify_no_local_entity() -> None:
    payload = {"results": {"companies": []}}
    result = classify_opencorporates_payload(
        payload, "Northwind Analytics", "northwindanalytics.example", "DE"
    )
    assert result.status == ENTITY_NO_LOCAL


def test_classify_ambiguous_candidates_need_manual_check() -> None:
    payload = {
        "results": {
            "companies": [
                {
                    "company": {
                        "name": "Northwind Traders Limited",
                        "jurisdiction_code": "gb",
                        "inactive": False,
                    }
                }
            ]
        }
    }
    result = classify_opencorporates_payload(
        payload, "Northwind Analytics", "northwindanalytics.example", "GB"
    )
    assert result.status == ENTITY_MANUAL


def test_classify_malformed_payload_needs_manual_check() -> None:
    result = classify_opencorporates_payload({"oops": True}, "Acme", "acme.example", "DE")
    assert result.status == ENTITY_MANUAL


def test_fixture_registry(tmp_path) -> None:
    path = tmp_path / "registry.json"
    path.write_text(
        '{"acme.example|DE": {"status": "no_local_entity_found", "notes": "none"}}',
        encoding="utf-8",
    )
    checker = FixtureRegistryChecker.from_path(path)
    result = checker.check("Acme", "acme.example", "DE")
    assert result.status == ENTITY_NO_LOCAL
    missing = checker.check("Acme", "acme.example", "FR")
    assert missing.status == ENTITY_MANUAL
