from __future__ import annotations

from cross_border_eor_join.countries import (
    is_cross_border,
    is_generic_remote,
    normalize_hq_country,
    parse_country,
)
from cross_border_eor_join.jobs import isolate_cross_border, normalize_jobs
from cross_border_eor_join.models import Company, JobPosting


def test_parse_country_names_and_aliases() -> None:
    assert parse_country("Berlin, Germany") == "DE"
    assert parse_country("London, United Kingdom") == "GB"
    assert parse_country("London, UK") == "GB"
    assert parse_country("Amsterdam, Netherlands") == "NL"
    assert parse_country("Remote - Germany") == "DE"
    assert parse_country("Toronto, Canada") == "CA"
    assert parse_country("Mexico City, Mexico") == "MX"
    assert parse_country("USA") == "US"
    assert parse_country("United States") == "US"


def test_parse_us_and_canada_localities() -> None:
    assert parse_country("San Francisco, CA") == "US"
    assert parse_country("Austin, Texas") == "US"
    assert parse_country("Indianapolis, IN") == "US"
    assert parse_country("Wilmington, DE") == "US"
    assert parse_country("Toronto, ON") == "CA"
    assert parse_country("Atlanta, Georgia") == "US"


def test_country_hint_wins() -> None:
    assert parse_country("Amsterdam", country_hint="NL") == "NL"
    assert parse_country("Madrid", country_hint="Spain") == "ES"


def test_generic_remote_without_country_is_filtered() -> None:
    for location in (
        "Remote - Global",
        "Worldwide",
        "Anywhere",
        "Remote",
        "Remote - EMEA",
        "Work from anywhere",
    ):
        assert parse_country(location) is None
        assert is_generic_remote(location) is True


def test_remote_with_named_country_is_kept() -> None:
    assert parse_country("Remote - Germany") == "DE"
    assert is_generic_remote("Remote - Germany") is False
    assert parse_country("Remote, United Kingdom") == "GB"


def test_hq_country_normalization() -> None:
    assert normalize_hq_country("United States") == "US"
    assert normalize_hq_country("uk") == "GB"
    assert normalize_hq_country("DE") == "DE"


def test_cross_border_isolation() -> None:
    company = Company("Northwind Analytics", "northwindanalytics.example", "US")
    postings = [
        JobPosting(company.company_name, company.domain, "DE role", "Berlin, Germany"),
        JobPosting(company.company_name, company.domain, "HQ role", "San Francisco, CA"),
        JobPosting(company.company_name, company.domain, "Global role", "Remote - Global"),
        JobPosting(company.company_name, company.domain, "Remote DE", "Remote - Germany"),
    ]
    normalized = normalize_jobs(postings)
    kept = isolate_cross_border(normalized, {company.domain: company})
    countries = sorted({job.job_country for job in kept})
    titles = sorted({job.posting.title for job in kept})
    assert countries == ["DE"]
    assert titles == ["DE role", "Remote DE"]
    assert is_cross_border("DE", "US") is True
    assert is_cross_border("US", "US") is False
    assert is_cross_border(None, "US") is False
