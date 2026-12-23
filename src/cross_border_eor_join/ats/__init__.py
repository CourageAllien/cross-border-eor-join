from __future__ import annotations

from cross_border_eor_join.ats.ashby import fetch_ashby_jobs, parse_ashby_payload
from cross_border_eor_join.ats.csv_feed import load_jobs_csv
from cross_border_eor_join.ats.greenhouse import fetch_greenhouse_jobs, parse_greenhouse_payload
from cross_border_eor_join.ats.lever import fetch_lever_jobs, parse_lever_payload
from cross_border_eor_join.http import HttpError
from cross_border_eor_join.models import Company, JobPosting

ATS_FETCHERS = {
    "greenhouse": fetch_greenhouse_jobs,
    "lever": fetch_lever_jobs,
    "ashby": fetch_ashby_jobs,
}


def fetch_company_jobs(company: Company) -> list[JobPosting]:
    provider = (company.ats_provider or "").strip().lower()
    board = (company.ats_board or "").strip()
    if not provider or not board:
        return []
    fetcher = ATS_FETCHERS.get(provider)
    if fetcher is None:
        raise ValueError(f"Unsupported ATS provider: {company.ats_provider}")
    return fetcher(company)


__all__ = [
    "ATS_FETCHERS",
    "HttpError",
    "fetch_ashby_jobs",
    "fetch_company_jobs",
    "fetch_greenhouse_jobs",
    "fetch_lever_jobs",
    "load_jobs_csv",
    "parse_ashby_payload",
    "parse_greenhouse_payload",
    "parse_lever_payload",
]
