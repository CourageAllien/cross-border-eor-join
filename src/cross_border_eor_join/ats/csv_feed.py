from __future__ import annotations

import csv
from pathlib import Path

from cross_border_eor_join.models import JobPosting

REQUIRED_JOB_COLUMNS = ("company_name", "domain", "title", "location")


def load_jobs_csv(path: str | Path) -> list[JobPosting]:
    csv_path = Path(path)
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError(f"Jobs CSV has no header: {csv_path}")
        missing = [col for col in REQUIRED_JOB_COLUMNS if col not in reader.fieldnames]
        if missing:
            raise ValueError(f"Jobs CSV missing columns {missing}: {csv_path}")
        postings: list[JobPosting] = []
        for row in reader:
            extra_raw = (row.get("extra_locations") or "").strip()
            extra = tuple(part.strip() for part in extra_raw.split("|") if part.strip())
            postings.append(
                JobPosting(
                    company_name=(row.get("company_name") or "").strip(),
                    domain=(row.get("domain") or "").strip().lower(),
                    title=(row.get("title") or "").strip(),
                    location_raw=(row.get("location") or "").strip(),
                    url=(row.get("url") or "").strip(),
                    ats_provider=(row.get("ats_provider") or "csv").strip().lower(),
                    job_id=(row.get("job_id") or "").strip(),
                    country_hint=(row.get("country") or row.get("country_hint") or "").strip(),
                    extra_locations=extra,
                )
            )
        return postings
