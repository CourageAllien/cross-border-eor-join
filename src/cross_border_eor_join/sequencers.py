from __future__ import annotations

from typing import Iterable

SEQUENCER_CHOICES = ("instantly", "smartlead", "plusvibe", "generic", "all")
DEFAULT_SEQUENCER = "instantly"
NAMED_SEQUENCERS = ("instantly", "smartlead", "plusvibe", "generic")

# Instantly rejects column names longer than 20 characters.
INSTANTLY_MAX_HEADER = 20

SEQUENCER_FIELDS: dict[str, list[str]] = {
    "instantly": [
        "email",
        "first_name",
        "last_name",
        "company_name",
        "website",
        "subject",
        "body",
        "target_country",
        "hq_country",
        "entity_status",
        "role_count",
        "sample_roles",
    ],
    "smartlead": [
        "email",
        "first_name",
        "last_name",
        "company_name",
        "website",
        "location",
        "subject",
        "body",
        "hq_country",
        "target_country",
        "entity_status",
        "role_count",
        "sample_roles",
    ],
    "plusvibe": [
        "email",
        "first_name",
        "last_name",
        "company_name",
        "company_website",
        "subject",
        "body",
        "target_country",
        "hq_country",
        "entity_status",
        "role_count",
        "sample_roles",
    ],
    "generic": [
        "email",
        "first_name",
        "last_name",
        "company_name",
        "domain",
        "website",
        "hq_country",
        "target_country",
        "target_country_name",
        "entity_status",
        "role_count",
        "sample_roles",
        "subject",
        "body",
    ],
}


def normalize_sequencer(value: str | None) -> str:
    sequencer = (value or DEFAULT_SEQUENCER).strip().lower()
    if sequencer not in SEQUENCER_CHOICES:
        allowed = ", ".join(SEQUENCER_CHOICES)
        raise ValueError(f"Unknown sequencer {value!r}. Choose one of: {allowed}")
    return sequencer


def website_for(domain: str) -> str:
    host = (domain or "").strip()
    if not host:
        return ""
    if host.startswith("http://") or host.startswith("https://"):
        return host
    return f"https://{host}"


def format_draft(draft: dict[str, str], sequencer: str) -> dict[str, str]:
    sequencer = normalize_sequencer(sequencer)
    if sequencer == "all":
        sequencer = DEFAULT_SEQUENCER
    website = draft.get("website") or website_for(draft.get("domain", ""))
    canonical = {
        "email": draft.get("email", ""),
        "first_name": draft.get("first_name", ""),
        "last_name": draft.get("last_name", ""),
        "company_name": draft.get("company_name", ""),
        "domain": draft.get("domain", ""),
        "website": website,
        "company_website": website,
        "location": draft.get("target_country_name") or draft.get("target_country", ""),
        "hq_country": draft.get("hq_country", ""),
        "target_country": draft.get("target_country", ""),
        "target_country_name": draft.get("target_country_name", ""),
        "entity_status": draft.get("entity_status", ""),
        "role_count": draft.get("role_count", ""),
        "sample_roles": draft.get("sample_roles", ""),
        "subject": draft.get("subject", ""),
        "body": draft.get("body", ""),
    }
    fields = SEQUENCER_FIELDS[sequencer]
    row = {field: canonical.get(field, "") for field in fields}
    if sequencer == "instantly":
        _assert_instantly_headers(fields)
    return row


def format_drafts(drafts: Iterable[dict[str, str]], sequencer: str) -> list[dict[str, str]]:
    return [format_draft(draft, sequencer) for draft in drafts]


def fields_for(sequencer: str) -> list[str]:
    sequencer = normalize_sequencer(sequencer)
    if sequencer == "all":
        sequencer = DEFAULT_SEQUENCER
    return list(SEQUENCER_FIELDS[sequencer])


def draft_output_paths(output_dir, sequencer: str) -> list[tuple[str, object]]:
    """Return (sequencer_name, path) pairs to write for this run."""
    from pathlib import Path

    directory = Path(output_dir)
    sequencer = normalize_sequencer(sequencer)
    if sequencer == "all":
        paths = [(DEFAULT_SEQUENCER, directory / "email_drafts.csv")]
        for name in NAMED_SEQUENCERS:
            paths.append((name, directory / f"email_drafts_{name}.csv"))
        return paths
    return [(sequencer, directory / "email_drafts.csv")]


def _assert_instantly_headers(fields: list[str]) -> None:
    too_long = [field for field in fields if len(field) > INSTANTLY_MAX_HEADER]
    if too_long:
        raise ValueError(f"Instantly headers exceed 20 characters: {too_long}")
