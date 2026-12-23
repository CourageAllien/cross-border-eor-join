from __future__ import annotations

import csv
from pathlib import Path

from cross_border_eor_join.countries import normalize_hq_country
from cross_border_eor_join.models import Company

REQUIRED_COMPANY_COLUMNS = ("company_name", "domain", "hq_country")


def load_companies_csv(path: str | Path) -> list[Company]:
    csv_path = Path(path)
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError(f"Companies CSV has no header: {csv_path}")
        missing = [col for col in REQUIRED_COMPANY_COLUMNS if col not in reader.fieldnames]
        if missing:
            raise ValueError(f"Companies CSV missing columns {missing}: {csv_path}")
        companies: list[Company] = []
        for row in reader:
            name = (row.get("company_name") or "").strip()
            domain = (row.get("domain") or "").strip().lower()
            if not name or not domain:
                continue
            hq = normalize_hq_country(row.get("hq_country") or "")
            extra = {
                key: (value or "").strip()
                for key, value in row.items()
                if key
                not in {
                    "company_name",
                    "domain",
                    "hq_country",
                    "ats_provider",
                    "ats_board",
                    "contact_email",
                    "contact_first_name",
                    "contact_last_name",
                    "email",
                    "first_name",
                    "last_name",
                }
            }
            companies.append(
                Company(
                    company_name=name,
                    domain=domain,
                    hq_country=hq,
                    ats_provider=(row.get("ats_provider") or "").strip().lower(),
                    ats_board=(row.get("ats_board") or row.get("ats_slug") or "").strip(),
                    contact_email=(row.get("contact_email") or row.get("email") or "").strip(),
                    contact_first_name=(
                        row.get("contact_first_name") or row.get("first_name") or ""
                    ).strip(),
                    contact_last_name=(
                        row.get("contact_last_name") or row.get("last_name") or ""
                    ).strip(),
                    extra=extra,
                )
            )
        return companies
