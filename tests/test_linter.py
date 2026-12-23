from __future__ import annotations

from cross_border_eor_join.copygen import draft_email
from cross_border_eor_join.linter import lint_draft, lint_text
from cross_border_eor_join.models import ENTITY_EXISTS, ENTITY_NO_LOCAL, Trigger


def _trigger(**overrides) -> Trigger:
    data = dict(
        company_name="Northwind Analytics",
        domain="northwindanalytics.example",
        hq_country="US",
        target_country="DE",
        target_country_name="Germany",
        entity_status=ENTITY_NO_LOCAL,
        registry_source="fixture",
        registry_notes="",
        role_count=2,
        sample_roles="Staff Data Engineer",
        job_urls="",
        contact_email="alex@northwindanalytics.example",
        contact_first_name="Alex",
        contact_last_name="Chen",
    )
    data.update(overrides)
    return Trigger(**data)


def test_linter_rejects_emoji_dashes_and_dollar_prices() -> None:
    assert any(issue.rule == "emoji" for issue in lint_text("Hello 👋"))
    assert any(issue.rule == "em_dash" for issue in lint_text("Hello — there"))
    assert any(issue.rule == "en_dash" for issue in lint_text("Hello – there"))
    assert any(issue.rule == "dollar_price" for issue in lint_text("Plans start at $499"))
    assert lint_text("Plans start at 499 USD") == []


def test_linter_rejects_surveillance_phrases() -> None:
    issues = lint_text("I saw your job post in Germany")
    assert any(issue.rule == "surveillance_phrase" for issue in issues)
    issues = lint_text("I checked your corporate registry")
    assert any(issue.rule == "surveillance_phrase" for issue in issues)


def test_generated_copy_passes_linter_and_stays_subtle() -> None:
    draft = draft_email(_trigger())
    assert draft is not None
    assert lint_draft(draft["subject"], draft["body"]) == []
    lowered = draft["body"].lower()
    assert "job post" not in lowered
    assert "registry" not in lowered
    assert "hiring guide for germany" in lowered
    assert "employer taxes" in lowered
    assert "local compliance" in lowered
    assert "local subsidiary" in lowered
    assert "—" not in draft["body"]
    assert "–" not in draft["body"]


def test_no_draft_when_entity_exists() -> None:
    assert draft_email(_trigger(entity_status=ENTITY_EXISTS)) is None
