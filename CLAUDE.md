# Cross-Border EOR Join

This repo is a portable Python CLI. Use it to find companies hiring outside HQ, classify local-entity status, and draft EOR emails. Never send email from this project.

## Layout

- `src/cross_border_eor_join/`: pipeline, ATS adapters, country parser, registry checker, SQLite cache, copy linter
- `data/sample_companies.csv`: target accounts
- `data/sample_jobs.csv`: offline job fixture
- `data/sample_registry.json`: offline registry fixture
- `outputs/`: generated triggers, country breakdown, sequencer-ready drafts
- `state/seen.db`: `(domain, target_country)` dedup cache

## CLI

```bash
pip install -e ".[dev]"
python -m cross_border_eor_join run --sample --reset-state
python -m cross_border_eor_join run --sample --reset-state --sequencer instantly
python -m cross_border_eor_join run --sample --reset-state --sequencer all
python -m cross_border_eor_join lint outputs/email_drafts.csv
pytest -q
```

Live mode omits `--sample` and fetches public ATS JSON. Pass `--jobs-csv path.csv` for offline or custom feeds.

## Sequencer exports

`--sequencer` accepts `instantly` (default), `smartlead`, `plusvibe`, `generic`, or `all`.

- Instantly.ai: `email`, `first_name`, `last_name`, `company_name`, `website`, `subject`, `body`, plus flat custom variables under 20 characters
- Smartlead: the same lead fields plus `location` and custom fields
- PlusVibe: `company_website` instead of `website`, plus custom variables
- Generic: portable CSV for any other CSV-based sequencer
- `all`: writes `email_drafts.csv` in Instantly format and `email_drafts_<sequencer>.csv` for each format

Keep every export draft-only. Never call a sending API.

## ATS adapters

| Provider | Public endpoint | Board field |
| --- | --- | --- |
| Greenhouse | `https://boards-api.greenhouse.io/v1/boards/{board}/jobs` | `ats_board` token |
| Lever | `https://api.lever.co/v0/postings/{site}?mode=json` | Lever site slug |
| Ashby | `https://api.ashbyhq.com/posting-api/job-board/{board}` | Ashby jobs page name |

Lever EU boards fall back to `https://api.eu.lever.co/v0/postings/{site}?mode=json`.

Parsers live in `src/cross_border_eor_join/ats/`. Add a new provider by implementing `fetch_*` and `parse_*`, then registering it in `ATS_FETCHERS`.

## Country parsing

`countries.py` maps location strings to ISO 3166-1 alpha-2 codes. Keep a role only when a specific country is identified and `job_country != hq_country`. Drop `Remote - Global`, `Worldwide`, `Anywhere`, and region-only labels such as `EMEA` unless a country is named (`Remote - Germany` stays).

## Registry checker

`registry.py` is pluggable.

- `OpenCorporatesRegistryChecker` runs when `OPENCORPORATES_API_KEY` is set
- `FallbackRegistryChecker` returns `needs_manual_check` when the key is missing
- `FixtureRegistryChecker` reads a JSON map of `domain|COUNTRY`

Classifications: `no_local_entity_found`, `entity_exists`, `needs_manual_check`. API failures must degrade to `needs_manual_check`.

## Environment

Copy `.env.example` to `.env`.

- `OPENCORPORATES_API_KEY`: optional OpenCorporates token
- `SENDER_NAME`: draft sign-off only

## Copy rules

Drafts must read like a useful hiring-guide note. They must never say that a job post was seen or that a corporate registry was checked.

The linter in `linter.py` enforces:

- no emoji
- no em dash `—` or en dash `–`
- no `$` before prices
- no surveillance phrases about job posts or registries

`copygen.py` skips drafts when `entity_status` is `entity_exists`. The pipeline fails if generated copy does not pass the linter.

## Dedup

`state.py` stores seen `(domain, target_country)` pairs in SQLite. Re-running skips those pairs unless `--include-seen` is set. `--reset-state` clears the cache.

## Do not

- Send email or call a sending API
- Put secrets in git
- Treat a missing registry key as a hard failure
