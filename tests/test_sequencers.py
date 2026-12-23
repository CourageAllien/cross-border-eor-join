from __future__ import annotations

import csv
from pathlib import Path

from cross_border_eor_join.cli import main
from cross_border_eor_join.copygen import draft_email
from cross_border_eor_join.linter import lint_drafts
from cross_border_eor_join.models import ENTITY_NO_LOCAL, Trigger
from cross_border_eor_join.sequencers import (
    INSTANTLY_MAX_HEADER,
    SEQUENCER_FIELDS,
    fields_for,
    format_draft,
    normalize_sequencer,
)

ROOT = Path(__file__).resolve().parents[1]


def _draft() -> dict[str, str]:
    trigger = Trigger(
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
    draft = draft_email(trigger)
    assert draft is not None
    return draft


def test_default_sequencer_is_instantly() -> None:
    assert normalize_sequencer(None) == "instantly"
    assert fields_for("instantly")[:7] == [
        "email",
        "first_name",
        "last_name",
        "company_name",
        "website",
        "subject",
        "body",
    ]


def test_instantly_headers_stay_within_limit() -> None:
    assert all(len(field) <= INSTANTLY_MAX_HEADER for field in SEQUENCER_FIELDS["instantly"])


def test_format_draft_for_each_sequencer() -> None:
    draft = _draft()

    instantly = format_draft(draft, "instantly")
    assert list(instantly) == SEQUENCER_FIELDS["instantly"]
    assert instantly["website"] == "https://northwindanalytics.example"
    assert instantly["target_country"] == "DE"
    assert "domain" not in instantly

    smartlead = format_draft(draft, "smartlead")
    assert list(smartlead) == SEQUENCER_FIELDS["smartlead"]
    assert smartlead["location"] == "Germany"
    assert smartlead["website"] == "https://northwindanalytics.example"

    plusvibe = format_draft(draft, "plusvibe")
    assert list(plusvibe) == SEQUENCER_FIELDS["plusvibe"]
    assert plusvibe["company_website"] == "https://northwindanalytics.example"

    generic = format_draft(draft, "generic")
    assert list(generic) == SEQUENCER_FIELDS["generic"]
    assert generic["domain"] == "northwindanalytics.example"
    assert generic["target_country_name"] == "Germany"

    for row in (instantly, smartlead, plusvibe, generic):
        assert lint_drafts([row]) == []
        assert "job post" not in row["body"].lower()
        assert "registry" not in row["body"].lower()


def test_unknown_sequencer_raises() -> None:
    try:
        normalize_sequencer("mailchimp")
    except ValueError as exc:
        assert "Unknown sequencer" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_cli_sequencer_formats(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(ROOT)
    output_dir = tmp_path / "outputs"
    state_db = tmp_path / "seen.db"

    code = main(
        [
            "run",
            "--sample",
            "--reset-state",
            "--sequencer",
            "smartlead",
            "--output-dir",
            str(output_dir),
            "--state-db",
            str(state_db),
        ]
    )
    assert code == 0
    with (output_dir / "email_drafts.csv").open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == SEQUENCER_FIELDS["smartlead"]
        rows = list(reader)
    assert rows
    assert rows[0]["location"]
    assert main(["lint", str(output_dir / "email_drafts.csv")]) == 0


def test_cli_sequencer_all_writes_each_format(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(ROOT)
    output_dir = tmp_path / "outputs"
    state_db = tmp_path / "seen.db"
    code = main(
        [
            "run",
            "--sample",
            "--reset-state",
            "--sequencer",
            "all",
            "--output-dir",
            str(output_dir),
            "--state-db",
            str(state_db),
        ]
    )
    assert code == 0
    expected = {
        "email_drafts.csv": SEQUENCER_FIELDS["instantly"],
        "email_drafts_instantly.csv": SEQUENCER_FIELDS["instantly"],
        "email_drafts_smartlead.csv": SEQUENCER_FIELDS["smartlead"],
        "email_drafts_plusvibe.csv": SEQUENCER_FIELDS["plusvibe"],
        "email_drafts_generic.csv": SEQUENCER_FIELDS["generic"],
    }
    for filename, headers in expected.items():
        path = output_dir / filename
        assert path.is_file(), filename
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            assert reader.fieldnames == headers
            rows = list(reader)
        assert rows
        assert lint_drafts(rows) == []
