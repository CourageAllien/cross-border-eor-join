from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


ENTITY_NO_LOCAL = "no_local_entity_found"
ENTITY_EXISTS = "entity_exists"
ENTITY_MANUAL = "needs_manual_check"

VALID_ENTITY_STATUSES = {ENTITY_NO_LOCAL, ENTITY_EXISTS, ENTITY_MANUAL}


@dataclass(frozen=True)
class Company:
    company_name: str
    domain: str
    hq_country: str
    ats_provider: str = ""
    ats_board: str = ""
    contact_email: str = ""
    contact_first_name: str = ""
    contact_last_name: str = ""
    extra: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class JobPosting:
    company_name: str
    domain: str
    title: str
    location_raw: str
    url: str = ""
    ats_provider: str = ""
    job_id: str = ""
    country_hint: str = ""
    extra_locations: tuple[str, ...] = ()


@dataclass(frozen=True)
class NormalizedJob:
    posting: JobPosting
    job_country: str
    location_raw: str


@dataclass(frozen=True)
class RegistryResult:
    status: str
    source: str
    notes: str = ""
    matched_name: str = ""
    jurisdiction_code: str = ""
    company_number: str = ""
    opencorporates_url: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "source": self.source,
            "notes": self.notes,
            "matched_name": self.matched_name,
            "jurisdiction_code": self.jurisdiction_code,
            "company_number": self.company_number,
            "opencorporates_url": self.opencorporates_url,
        }


@dataclass
class Trigger:
    company_name: str
    domain: str
    hq_country: str
    target_country: str
    target_country_name: str
    entity_status: str
    registry_source: str
    registry_notes: str
    role_count: int
    sample_roles: str
    job_urls: str
    contact_email: str = ""
    contact_first_name: str = ""
    contact_last_name: str = ""
    matched_entity_name: str = ""
    first_seen_at: str = ""

    def to_row(self) -> dict[str, str]:
        return {
            "company_name": self.company_name,
            "domain": self.domain,
            "hq_country": self.hq_country,
            "target_country": self.target_country,
            "target_country_name": self.target_country_name,
            "entity_status": self.entity_status,
            "registry_source": self.registry_source,
            "registry_notes": self.registry_notes,
            "matched_entity_name": self.matched_entity_name,
            "role_count": str(self.role_count),
            "sample_roles": self.sample_roles,
            "job_urls": self.job_urls,
            "contact_email": self.contact_email,
            "contact_first_name": self.contact_first_name,
            "contact_last_name": self.contact_last_name,
            "first_seen_at": self.first_seen_at,
        }
