from __future__ import annotations

from typing import Any

from cross_border_eor_join.http import fetch_json
from cross_border_eor_join.models import Company, JobPosting

ASHBY_JOBS_URL = "https://api.ashbyhq.com/posting-api/job-board/{board}"


def fetch_ashby_jobs(company: Company) -> list[JobPosting]:
    url = ASHBY_JOBS_URL.format(board=company.ats_board)
    payload = fetch_json(url)
    return parse_ashby_payload(payload, company)


def parse_ashby_payload(payload: Any, company: Company) -> list[JobPosting]:
    jobs = payload.get("jobs", []) if isinstance(payload, dict) else []
    postings: list[JobPosting] = []
    for job in jobs:
        if not isinstance(job, dict):
            continue
        if job.get("isListed") is False:
            continue
        location = str(job.get("location") or "")
        country_hint = _ashby_country(job.get("address"))
        extra: list[str] = []
        secondary = job.get("secondaryLocations") or []
        if isinstance(secondary, list):
            for item in secondary:
                if isinstance(item, dict):
                    label = str(item.get("location") or "")
                    country = ""
                    address = item.get("address")
                    if isinstance(address, dict):
                        country = str(address.get("addressCountry") or "")
                    extra.append(", ".join(part for part in (label, country) if part))
                elif item:
                    extra.append(str(item))
        postings.append(
            JobPosting(
                company_name=company.company_name,
                domain=company.domain,
                title=str(job.get("title") or "").strip(),
                location_raw=location.strip(),
                url=str(job.get("jobUrl") or job.get("applyUrl") or ""),
                ats_provider="ashby",
                job_id=str(job.get("id") or ""),
                country_hint=country_hint,
                extra_locations=tuple(part for part in extra if part),
            )
        )
    return postings


def _ashby_country(address: Any) -> str:
    if not isinstance(address, dict):
        return ""
    postal = address.get("postalAddress")
    if isinstance(postal, dict):
        return str(postal.get("addressCountry") or "")
    return str(address.get("addressCountry") or "")
