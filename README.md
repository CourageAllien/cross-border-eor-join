# Cross-Border Hiring vs. Local-Entity Join

Portable Python CLI for Employer of Record and global payroll outbound. It finds companies that are hiring in a country other than HQ, checks whether a local legal entity already exists, and drafts country-specific emails.

The tool writes drafts only. It never sends email.

## What it does

1. Reads a target-company CSV with `company_name`, `domain`, `hq_country`, and ATS board fields.
2. Pulls live open roles from public Greenhouse, Lever, and Ashby JSON APIs, or from a `--jobs-csv` feed.
3. Normalizes job locations to ISO country codes and keeps roles where `job_country != hq_country`.
4. Drops generic `Remote - Global`, `Worldwide`, and similar roles unless a specific foreign country is named.
5. Checks a pluggable corporate-registry adapter:
   - OpenCorporates when `OPENCORPORATES_API_KEY` is set
   - otherwise `needs_manual_check`, without failing the run
6. Deduplicates `(domain, target_country)` in `state/seen.db`.
7. Writes:
   - `outputs/cross_border_triggers.csv`
   - `outputs/country_breakdown.json`
   - `outputs/email_drafts.csv` (PlusVibe-ready)

Each `(company, target_country)` is classified as `no_local_entity_found`, `entity_exists`, or `needs_manual_check`. Drafts are generated for the first and third statuses.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

## Sample run

The sample path is fully offline. It uses `data/sample_companies.csv`, `data/sample_jobs.csv`, and `data/sample_registry.json`.

```bash
python -m cross_border_eor_join run --sample --reset-state
python -m cross_border_eor_join lint outputs/email_drafts.csv
pytest -q
```

## Live ATS run

```bash
python -m cross_border_eor_join run --companies data/sample_companies.csv
```

Replace the sample file with real board tokens:

| Column | Meaning |
| --- | --- |
| `ats_provider` | `greenhouse`, `lever`, or `ashby` |
| `ats_board` | Greenhouse board token, Lever site slug, or Ashby jobs page name |

Public endpoints:

- Greenhouse: `https://boards-api.greenhouse.io/v1/boards/{board}/jobs`
- Lever: `https://api.lever.co/v0/postings/{site}?mode=json` (EU boards fall back to `api.eu.lever.co`)
- Ashby: `https://api.ashbyhq.com/posting-api/job-board/{board}`

Offline or custom feeds:

```bash
python -m cross_border_eor_join run --companies targets.csv --jobs-csv jobs.csv
```

Jobs CSV columns: `company_name`, `domain`, `title`, `location`. Optional: `url`, `country`, `ats_provider`, `job_id`, `extra_locations`.

## Registry checker

Set `OPENCORPORATES_API_KEY` in `.env` to search OpenCorporates by company name and `country_code`. If the key is missing, the API errors, or the match is ambiguous, the row is marked `needs_manual_check`.

A fixture file can be passed with `--registry-fixture data/sample_registry.json`.

## Copy rules

Drafts share an updated country hiring guide covering employer taxes, local compliance, and onboarding the first few hires without a months-long subsidiary setup.

The built-in linter rejects:

- emoji
- em dashes and en dashes
- `$` before prices
- phrases that reveal job-board or registry surveillance

## Useful flags

```bash
python -m cross_border_eor_join run --sample --include-seen
python -m cross_border_eor_join run --companies targets.csv --jobs-csv jobs.csv --reset-state
python -m cross_border_eor_join lint outputs/email_drafts.csv
```

## Claude Code

See `CLAUDE.md` and `.claude/skills/cross-border-eor-join/SKILL.md`.
