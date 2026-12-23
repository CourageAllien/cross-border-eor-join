from __future__ import annotations

import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from cross_border_eor_join.ats import fetch_company_jobs, load_jobs_csv
from cross_border_eor_join.companies import load_companies_csv
from cross_border_eor_join.copygen import draft_email
from cross_border_eor_join.countries import country_name
from cross_border_eor_join.http import HttpError
from cross_border_eor_join.jobs import isolate_cross_border, normalize_jobs
from cross_border_eor_join.linter import lint_drafts
from cross_border_eor_join.models import Company, JobPosting, Trigger
from cross_border_eor_join.outputs import write_country_breakdown, write_sequencer_drafts, write_triggers_csv
from cross_border_eor_join.registry import RegistryChecker, build_registry_checker
from cross_border_eor_join.sequencers import DEFAULT_SEQUENCER, normalize_sequencer
from cross_border_eor_join.state import SeenCache


@dataclass
class PipelineConfig:
    companies_csv: Path
    jobs_csv: Path | None = None
    output_dir: Path = Path("outputs")
    state_db: Path = Path("state/seen.db")
    registry_fixture: Path | None = None
    include_seen: bool = False
    reset_state: bool = False
    sequencer: str = DEFAULT_SEQUENCER


@dataclass
class PipelineResult:
    triggers: list[Trigger]
    drafts: list[dict[str, str]]
    skipped_seen: int
    jobs_fetched: int
    cross_border_roles: int
    draft_files: list[Path]


def run_pipeline(config: PipelineConfig, checker: RegistryChecker | None = None) -> PipelineResult:
    companies = load_companies_csv(config.companies_csv)
    companies_by_domain = {company.domain: company for company in companies}
    postings = _collect_jobs(companies, config.jobs_csv)
    normalized = normalize_jobs(postings)
    cross_border = isolate_cross_border(normalized, companies_by_domain)

    grouped: dict[tuple[str, str], list] = defaultdict(list)
    for job in cross_border:
        grouped[(job.posting.domain.lower(), job.job_country)].append(job)

    registry = checker or build_registry_checker(config.registry_fixture)
    triggers: list[Trigger] = []
    skipped_seen = 0

    with SeenCache(config.state_db) as cache:
        if config.reset_state:
            cache.reset()
        for (domain, target_country), jobs in sorted(grouped.items()):
            company = companies_by_domain.get(domain)
            if company is None:
                company = _company_from_job(jobs[0].posting)
            already_seen = cache.has(domain, target_country)
            first_seen = cache.remember(domain, target_country, company.company_name)
            if already_seen and not config.include_seen:
                skipped_seen += 1
                continue
            registry_result = registry.check(company.company_name, company.domain, target_country)
            titles = []
            urls = []
            for job in jobs:
                if job.posting.title and job.posting.title not in titles:
                    titles.append(job.posting.title)
                if job.posting.url and job.posting.url not in urls:
                    urls.append(job.posting.url)
            triggers.append(
                Trigger(
                    company_name=company.company_name,
                    domain=company.domain,
                    hq_country=company.hq_country,
                    target_country=target_country,
                    target_country_name=country_name(target_country),
                    entity_status=registry_result.status,
                    registry_source=registry_result.source,
                    registry_notes=registry_result.notes,
                    role_count=len(jobs),
                    sample_roles=" | ".join(titles[:5]),
                    job_urls=" | ".join(urls[:5]),
                    contact_email=company.contact_email,
                    contact_first_name=company.contact_first_name,
                    contact_last_name=company.contact_last_name,
                    matched_entity_name=registry_result.matched_name,
                    first_seen_at=first_seen,
                )
            )

    drafts = []
    for trigger in triggers:
        draft = draft_email(trigger)
        if draft:
            drafts.append(draft)

    lint_issues = lint_drafts(drafts)
    if lint_issues:
        rendered = "; ".join(
            f"row {index} {issue.field} {issue.rule}: {issue.detail}" for index, issue in lint_issues
        )
        raise ValueError(f"Copy linter failed: {rendered}")

    write_triggers_csv(config.output_dir / "cross_border_triggers.csv", triggers)
    write_country_breakdown(config.output_dir / "country_breakdown.json", triggers)
    draft_files = write_sequencer_drafts(
        config.output_dir,
        drafts,
        sequencer=normalize_sequencer(config.sequencer),
    )

    return PipelineResult(
        triggers=triggers,
        drafts=drafts,
        skipped_seen=skipped_seen,
        jobs_fetched=len(postings),
        cross_border_roles=len(cross_border),
        draft_files=draft_files,
    )


def _collect_jobs(companies: list[Company], jobs_csv: Path | None) -> list[JobPosting]:
    if jobs_csv:
        jobs = load_jobs_csv(jobs_csv)
        allowed = {company.domain for company in companies}
        return [job for job in jobs if job.domain in allowed]
    postings: list[JobPosting] = []
    for company in companies:
        try:
            postings.extend(fetch_company_jobs(company))
        except (HttpError, ValueError) as exc:
            print(f"Warning: could not fetch jobs for {company.domain}: {exc}", file=sys.stderr)
    return postings


def _company_from_job(posting: JobPosting) -> Company:
    return Company(
        company_name=posting.company_name,
        domain=posting.domain,
        hq_country="",
    )
