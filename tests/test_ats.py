from __future__ import annotations

import json
from pathlib import Path

from cross_border_eor_join.ats.ashby import parse_ashby_payload
from cross_border_eor_join.ats.csv_feed import load_jobs_csv
from cross_border_eor_join.ats.greenhouse import parse_greenhouse_payload
from cross_border_eor_join.ats.lever import parse_lever_payload
from cross_border_eor_join.models import Company

FIXTURES = Path(__file__).parent / "fixtures"
COMPANY = Company(
    company_name="Northwind Analytics",
    domain="northwindanalytics.example",
    hq_country="US",
    ats_provider="greenhouse",
    ats_board="northwindanalytics",
)


def test_parse_greenhouse_payload() -> None:
    payload = json.loads((FIXTURES / "greenhouse.json").read_text(encoding="utf-8"))
    jobs = parse_greenhouse_payload(payload, COMPANY)
    assert len(jobs) == 2
    assert jobs[0].title == "Staff Data Engineer"
    assert jobs[0].location_raw == "Berlin, Germany"
    assert jobs[0].ats_provider == "greenhouse"
    assert jobs[0].url.endswith("/101")
    assert "Berlin" in jobs[0].extra_locations


def test_parse_lever_payload() -> None:
    payload = json.loads((FIXTURES / "lever.json").read_text(encoding="utf-8"))
    company = Company("Helio Payments", "heliopayments.example", "GB", "lever", "heliopayments")
    jobs = parse_lever_payload(payload, company)
    assert len(jobs) == 2
    assert jobs[0].title == "Payments Counsel"
    assert jobs[0].location_raw == "Amsterdam"
    assert jobs[0].country_hint == "NL"
    assert "Remote" in jobs[0].extra_locations
    assert jobs[1].location_raw == "Worldwide"


def test_parse_ashby_payload_skips_unlisted() -> None:
    payload = json.loads((FIXTURES / "ashby.json").read_text(encoding="utf-8"))
    company = Company("Cedar Robotics", "cedarrobotics.example", "DE", "ashby", "cedarrobotics")
    jobs = parse_ashby_payload(payload, company)
    assert len(jobs) == 1
    assert jobs[0].title == "Field Robotics Engineer"
    assert jobs[0].country_hint == "Spain"
    assert any("Barcelona" in item for item in jobs[0].extra_locations)


def test_load_jobs_csv(tmp_path: Path) -> None:
    path = tmp_path / "jobs.csv"
    path.write_text(
        "company_name,domain,title,location,url,country\n"
        "Northwind Analytics,northwindanalytics.example,AE,London United Kingdom,https://example/1,GB\n",
        encoding="utf-8",
    )
    jobs = load_jobs_csv(path)
    assert len(jobs) == 1
    assert jobs[0].country_hint == "GB"
    assert jobs[0].location_raw == "London United Kingdom"
