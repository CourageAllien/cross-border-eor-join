from __future__ import annotations

from cross_border_eor_join.countries import is_cross_border, is_generic_remote, parse_country
from cross_border_eor_join.models import Company, JobPosting, NormalizedJob


def expand_job_locations(posting: JobPosting) -> list[tuple[str, str]]:
    """Return (location_raw, country_hint) pairs for the primary and extra locations."""
    pairs = [(posting.location_raw, posting.country_hint)]
    for extra in posting.extra_locations:
        if extra and extra != posting.location_raw:
            pairs.append((extra, ""))
    # Deduplicate while preserving order.
    seen: set[tuple[str, str]] = set()
    unique: list[tuple[str, str]] = []
    for pair in pairs:
        if pair in seen:
            continue
        seen.add(pair)
        unique.append(pair)
    return unique


def normalize_jobs(postings: list[JobPosting]) -> list[NormalizedJob]:
    normalized: list[NormalizedJob] = []
    for posting in postings:
        for location_raw, hint in expand_job_locations(posting):
            country = parse_country(location_raw, country_hint=hint)
            if not country:
                continue
            if is_generic_remote(location_raw) and not country:
                continue
            normalized.append(
                NormalizedJob(posting=posting, job_country=country, location_raw=location_raw)
            )
    return normalized


def isolate_cross_border(
    jobs: list[NormalizedJob],
    companies_by_domain: dict[str, Company],
) -> list[NormalizedJob]:
    kept: list[NormalizedJob] = []
    for job in jobs:
        company = companies_by_domain.get(job.posting.domain.lower())
        hq = company.hq_country if company else ""
        if not hq:
            continue
        if is_generic_remote(job.location_raw) and not parse_country(job.location_raw, job.posting.country_hint):
            continue
        if is_cross_border(job.job_country, hq):
            kept.append(job)
    return kept
