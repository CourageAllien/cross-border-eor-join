from __future__ import annotations

from typing import Any

from cross_border_eor_join.http import fetch_json
from cross_border_eor_join.models import Company, JobPosting

GREENHOUSE_JOBS_URL = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs"


def fetch_greenhouse_jobs(company: Company) -> list[JobPosting]:
    url = GREENHOUSE_JOBS_URL.format(board=company.ats_board)
    payload = fetch_json(url)
    return parse_greenhouse_payload(payload, company)


def parse_greenhouse_payload(payload: Any, company: Company) -> list[JobPosting]:
    jobs = payload.get("jobs", []) if isinstance(payload, dict) else []
    postings: list[JobPosting] = []
    for job in jobs:
        if not isinstance(job, dict):
            continue
        location = ""
        loc = job.get("location")
        if isinstance(loc, dict):
            location = str(loc.get("name") or "")
        elif loc:
            location = str(loc)
        offices = job.get("offices") or []
        extra: list[str] = []
        if isinstance(offices, list):
            for office in offices:
                if isinstance(office, dict) and office.get("name"):
                    extra.append(str(office["name"]))
                elif office:
                    extra.append(str(office))
        postings.append(
            JobPosting(
                company_name=company.company_name,
                domain=company.domain,
                title=str(job.get("title") or "").strip(),
                location_raw=location.strip(),
                url=str(job.get("absolute_url") or ""),
                ats_provider="greenhouse",
                job_id=str(job.get("id") or ""),
                extra_locations=tuple(extra),
            )
        )
    return postings
