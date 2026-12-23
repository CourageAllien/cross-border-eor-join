from __future__ import annotations

import csv
import json
from pathlib import Path

from cross_border_eor_join.cli import main
from cross_border_eor_join.linter import lint_drafts
from cross_border_eor_join.pipeline import PipelineConfig, run_pipeline
from cross_border_eor_join.sequencers import SEQUENCER_FIELDS

ROOT = Path(__file__).resolve().parents[1]


def test_sample_pipeline_writes_outputs_and_dedups(tmp_path: Path) -> None:
    output_dir = tmp_path / "outputs"
    state_db = tmp_path / "seen.db"
    config = PipelineConfig(
        companies_csv=ROOT / "data" / "sample_companies.csv",
        jobs_csv=ROOT / "data" / "sample_jobs.csv",
        output_dir=output_dir,
        state_db=state_db,
        registry_fixture=ROOT / "data" / "sample_registry.json",
        reset_state=True,
    )
    first = run_pipeline(config)
    assert first.jobs_fetched == 17
    assert first.cross_border_roles >= 6
    statuses = {(row.domain, row.target_country): row.entity_status for row in first.triggers}
    assert statuses[("northwindanalytics.example", "DE")] == "no_local_entity_found"
    assert statuses[("northwindanalytics.example", "GB")] == "needs_manual_check"
    assert statuses[("heliopayments.example", "NL")] == "no_local_entity_found"
    assert statuses[("heliopayments.example", "US")] == "entity_exists"
    assert statuses[("cedarrobotics.example", "ES")] == "no_local_entity_found"
    assert statuses[("atlasfreight.example", "MX")] == "entity_exists"
    assert ("lumenhealth.example", "US") not in statuses

    triggers_path = output_dir / "cross_border_triggers.csv"
    drafts_path = output_dir / "email_drafts.csv"
    breakdown_path = output_dir / "country_breakdown.json"
    assert triggers_path.is_file()
    assert drafts_path.is_file()
    assert breakdown_path.is_file()

    with drafts_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == SEQUENCER_FIELDS["instantly"]
        drafts = list(reader)
    assert drafts
    assert lint_drafts(drafts) == []
    draft_keys = {(row["website"], row["target_country"]) for row in drafts}
    assert ("https://heliopayments.example", "US") not in draft_keys
    assert ("https://atlasfreight.example", "MX") not in draft_keys
    for row in drafts:
        assert "job post" not in row["body"].lower()
        assert "registry" not in row["body"].lower()

    breakdown = json.loads(breakdown_path.read_text(encoding="utf-8"))
    assert breakdown["trigger_count"] == len(first.triggers)
    assert "DE" in breakdown["countries"]

    second = run_pipeline(
        PipelineConfig(
            companies_csv=ROOT / "data" / "sample_companies.csv",
            jobs_csv=ROOT / "data" / "sample_jobs.csv",
            output_dir=output_dir,
            state_db=state_db,
            registry_fixture=ROOT / "data" / "sample_registry.json",
        )
    )
    assert second.triggers == []
    assert second.skipped_seen == len(first.triggers)


def test_cli_sample_and_lint(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(ROOT)
    output_dir = tmp_path / "outputs"
    state_db = tmp_path / "seen.db"
    code = main(
        [
            "run",
            "--sample",
            "--reset-state",
            "--output-dir",
            str(output_dir),
            "--state-db",
            str(state_db),
        ]
    )
    assert code == 0
    assert (output_dir / "email_drafts.csv").is_file()
    assert main(["lint", str(output_dir / "email_drafts.csv")]) == 0
