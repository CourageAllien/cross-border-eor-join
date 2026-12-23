from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Protocol
from urllib.parse import quote_plus

from cross_border_eor_join.envutil import env
from cross_border_eor_join.http import HttpError, fetch_json
from cross_border_eor_join.models import (
    ENTITY_EXISTS,
    ENTITY_MANUAL,
    ENTITY_NO_LOCAL,
    RegistryResult,
)

OPENCORPORATES_SEARCH = "https://api.opencorporates.com/v0.4/companies/search"
LEGAL_SUFFIXES = re.compile(
    r"\b(incorporated|inc|llc|ltd|limited|gmbh|ag|sa|sas|bv|plc|corp|corporation|co|company|pte|pty|oy|ab|as|nv)\b",
    re.IGNORECASE,
)


class RegistryChecker(Protocol):
    def check(self, company_name: str, domain: str, country: str) -> RegistryResult:
        ...


class FallbackRegistryChecker:
    """Used when no API key is configured. Never fails the pipeline."""

    def check(self, company_name: str, domain: str, country: str) -> RegistryResult:
        return RegistryResult(
            status=ENTITY_MANUAL,
            source="fallback",
            notes="OPENCORPORATES_API_KEY is not set; flag for manual registry review",
        )


class FixtureRegistryChecker:
    def __init__(self, mapping: dict[str, dict[str, str]]) -> None:
        self.mapping = mapping

    @classmethod
    def from_path(cls, path: str | Path) -> "FixtureRegistryChecker":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Registry fixture must be a JSON object")
        return cls(payload)

    def check(self, company_name: str, domain: str, country: str) -> RegistryResult:
        key = f"{domain.lower()}|{country.upper()}"
        row = self.mapping.get(key) or self.mapping.get(f"{company_name.lower()}|{country.upper()}")
        if not row:
            return RegistryResult(
                status=ENTITY_MANUAL,
                source="fixture",
                notes=f"No fixture row for {key}",
            )
        status = str(row.get("status") or ENTITY_MANUAL)
        if status not in {ENTITY_EXISTS, ENTITY_NO_LOCAL, ENTITY_MANUAL}:
            status = ENTITY_MANUAL
        return RegistryResult(
            status=status,
            source="fixture",
            notes=str(row.get("notes") or ""),
            matched_name=str(row.get("matched_name") or ""),
            jurisdiction_code=str(row.get("jurisdiction_code") or ""),
            company_number=str(row.get("company_number") or ""),
            opencorporates_url=str(row.get("opencorporates_url") or ""),
        )


class OpenCorporatesRegistryChecker:
    def __init__(self, api_key: str, timeout: int = 25) -> None:
        self.api_key = api_key
        self.timeout = timeout

    def check(self, company_name: str, domain: str, country: str) -> RegistryResult:
        country_code = country.lower()
        query = (
            f"{OPENCORPORATES_SEARCH}?q={quote_plus(company_name)}"
            f"&country_code={quote_plus(country_code)}"
            f"&inactive=false&order=score&per_page=10"
            f"&api_token={quote_plus(self.api_key)}"
        )
        try:
            payload = fetch_json(query, timeout=self.timeout)
        except HttpError as exc:
            return RegistryResult(
                status=ENTITY_MANUAL,
                source="opencorporates",
                notes=f"OpenCorporates request failed: {exc}",
            )
        except Exception as exc:  # noqa: BLE001 - keep pipeline running
            return RegistryResult(
                status=ENTITY_MANUAL,
                source="opencorporates",
                notes=f"OpenCorporates request failed: {exc}",
            )
        return classify_opencorporates_payload(payload, company_name, domain, country)


def classify_opencorporates_payload(
    payload: object,
    company_name: str,
    domain: str,
    country: str,
) -> RegistryResult:
    companies = _extract_companies(payload)
    if companies is None:
        return RegistryResult(
            status=ENTITY_MANUAL,
            source="opencorporates",
            notes="OpenCorporates response was missing a companies list",
        )
    active = [row for row in companies if not _is_inactive(row)]
    if not active:
        return RegistryResult(
            status=ENTITY_NO_LOCAL,
            source="opencorporates",
            notes=f"No active OpenCorporates match in {country.upper()}",
        )

    strong: list[dict] = []
    weak: list[dict] = []
    for row in active:
        if _jurisdiction_matches(row, country) and _name_matches(company_name, str(row.get("name") or "")):
            strong.append(row)
        elif _name_matches(company_name, str(row.get("name") or ""), loose=True):
            weak.append(row)

    if strong:
        best = strong[0]
        return RegistryResult(
            status=ENTITY_EXISTS,
            source="opencorporates",
            notes="Matched an active registered entity",
            matched_name=str(best.get("name") or ""),
            jurisdiction_code=str(best.get("jurisdiction_code") or ""),
            company_number=str(best.get("company_number") or ""),
            opencorporates_url=str(best.get("opencorporates_url") or ""),
        )
    if weak or active:
        sample = (weak or active)[0]
        return RegistryResult(
            status=ENTITY_MANUAL,
            source="opencorporates",
            notes="OpenCorporates returned candidates that need a manual name or jurisdiction review",
            matched_name=str(sample.get("name") or ""),
            jurisdiction_code=str(sample.get("jurisdiction_code") or ""),
            company_number=str(sample.get("company_number") or ""),
            opencorporates_url=str(sample.get("opencorporates_url") or ""),
        )
    return RegistryResult(
        status=ENTITY_NO_LOCAL,
        source="opencorporates",
        notes=f"No active OpenCorporates match in {country.upper()}",
    )


def build_registry_checker(
    fixture_path: str | Path | None = None,
    api_key: str | None = None,
) -> RegistryChecker:
    if fixture_path:
        return FixtureRegistryChecker.from_path(fixture_path)
    key = api_key if api_key is not None else env("OPENCORPORATES_API_KEY")
    if key:
        return OpenCorporatesRegistryChecker(key)
    return FallbackRegistryChecker()


def _extract_companies(payload: object) -> list[dict] | None:
    if not isinstance(payload, dict):
        return None
    results = payload.get("results")
    if not isinstance(results, dict):
        return None
    rows = results.get("companies")
    if rows is None:
        return []
    if not isinstance(rows, list):
        return None
    companies: list[dict] = []
    for item in rows:
        if isinstance(item, dict) and isinstance(item.get("company"), dict):
            companies.append(item["company"])
        elif isinstance(item, dict):
            companies.append(item)
    return companies


def _is_inactive(company: dict) -> bool:
    if company.get("inactive") is True:
        return True
    status = str(company.get("current_status") or "").lower()
    return status in {"dissolved", "inactive", "liquidation", "struck off"}


def _jurisdiction_matches(company: dict, country: str) -> bool:
    jurisdiction = str(company.get("jurisdiction_code") or "").lower()
    country_code = country.lower()
    return jurisdiction == country_code or jurisdiction.startswith(f"{country_code}_")


def _name_matches(query: str, candidate: str, loose: bool = False) -> bool:
    left = _normalize_name(query)
    right = _normalize_name(candidate)
    if not left or not right:
        return False
    if left == right:
        return True
    if left in right or right in left:
        return True
    left_tokens = set(left.split())
    right_tokens = set(right.split())
    if not left_tokens or not right_tokens:
        return False
    overlap = left_tokens & right_tokens
    if loose:
        return bool(overlap)
    return left_tokens <= right_tokens or right_tokens <= left_tokens


def _normalize_name(value: str) -> str:
    text = LEGAL_SUFFIXES.sub(" ", value.lower())
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()
