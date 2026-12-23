from __future__ import annotations

from typing import Any

from cross_border_eor_join.http import HttpError, fetch_json
from cross_border_eor_join.models import Company, JobPosting

LEVER_GLOBAL_URL = "https://api.lever.co/v0/postings/{board}?mode=json"
LEVER_EU_URL = "https://api.eu.lever.co/v0/postings/{board}?mode=json"


def fetch_lever_jobs(company: Company) -> list[JobPosting]:
    urls = [
        LEVER_GLOBAL_URL.format(board=company.ats_board),
        LEVER_EU_URL.format(board=company.ats_board),
    ]
    last_error: Exception | None = None
    for url in urls:
        try:
            payload = fetch_json(url)
            return parse_lever_payload(payload, company)
        except HttpError as exc:
            last_error = exc
            if exc.status not in {404, 400}:
                raise
    if last_error:
        raise last_error
    return []


def parse_lever_payload(payload: Any, company: Company) -> list[JobPosting]:
    jobs = payload if isinstance(payload, list) else []
    postings: list[JobPosting] = []
    for job in jobs:
        if not isinstance(job, dict):
            continue
        categories = job.get("categories") if isinstance(job.get("categories"), dict) else {}
        location = str(categories.get("location") or "")
        extra: list[str] = []
        all_locations = categories.get("allLocations") or []
        if isinstance(all_locations, list):
            extra.extend(str(item) for item in all_locations if item)
        country_hint = str(job.get("country") or "")
        details = categories.get("locationDetails")
        if isinstance(details, dict) and details.get("country"):
            country_hint = str(details.get("country") or country_hint)
        postings.append(
            JobPosting(
                company_name=company.company_name,
                domain=company.domain,
                title=str(job.get("text") or job.get("title") or "").strip(),
                location_raw=location.strip(),
                url=str(job.get("hostedUrl") or job.get("applyUrl") or ""),
                ats_provider="lever",
                job_id=str(job.get("id") or ""),
                country_hint=country_hint.strip(),
                extra_locations=tuple(extra),
            )
        )
    return postings
