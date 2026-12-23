from __future__ import annotations

import csv
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from cross_border_eor_join.models import Trigger
from cross_border_eor_join.sequencers import (
    DEFAULT_SEQUENCER,
    draft_output_paths,
    fields_for,
    format_drafts,
)

TRIGGER_FIELDS = [
    "company_name",
    "domain",
    "hq_country",
    "target_country",
    "target_country_name",
    "entity_status",
    "registry_source",
    "registry_notes",
    "matched_entity_name",
    "role_count",
    "sample_roles",
    "job_urls",
    "contact_email",
    "contact_first_name",
    "contact_last_name",
    "first_seen_at",
]

DRAFT_FIELDS = fields_for(DEFAULT_SEQUENCER)


def write_triggers_csv(path: Path, triggers: list[Trigger]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=TRIGGER_FIELDS)
        writer.writeheader()
        for trigger in triggers:
            writer.writerow(trigger.to_row())


def write_drafts_csv(
    path: Path,
    drafts: list[dict[str, str]],
    sequencer: str = DEFAULT_SEQUENCER,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = fields_for(sequencer)
    rows = format_drafts(drafts, sequencer)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fieldnames})


def write_sequencer_drafts(
    output_dir: Path,
    drafts: list[dict[str, str]],
    sequencer: str = DEFAULT_SEQUENCER,
) -> list[Path]:
    written: list[Path] = []
    for name, path in draft_output_paths(output_dir, sequencer):
        write_drafts_csv(path, drafts, sequencer=name)
        written.append(path)
    return written


def write_country_breakdown(path: Path, triggers: list[Trigger]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    grouped: dict[str, list[Trigger]] = defaultdict(list)
    for trigger in triggers:
        grouped[trigger.target_country].append(trigger)

    countries = {}
    for code, rows in sorted(grouped.items()):
        countries[code] = {
            "country_name": rows[0].target_country_name,
            "trigger_count": len(rows),
            "no_local_entity_found": sum(1 for row in rows if row.entity_status == "no_local_entity_found"),
            "entity_exists": sum(1 for row in rows if row.entity_status == "entity_exists"),
            "needs_manual_check": sum(1 for row in rows if row.entity_status == "needs_manual_check"),
            "companies": [
                {
                    "company_name": row.company_name,
                    "domain": row.domain,
                    "hq_country": row.hq_country,
                    "entity_status": row.entity_status,
                    "role_count": row.role_count,
                }
                for row in rows
            ],
        }

    payload = {
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "trigger_count": len(triggers),
        "country_count": len(countries),
        "countries": countries,
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
