---
name: cross-border-eor-join
description: Run the cross-border hiring vs local-entity join pipeline, lint EOR drafts, and keep copy within the playbook rules.
---

# Cross-Border EOR Join

Use this skill when the user wants to run, debug, or extend the EOR join playbook in this repository.

## When to use

- Refresh cross-border hiring triggers from ATS boards or a jobs CSV
- Classify local-entity status
- Draft emails for Instantly.ai, Smartlead, PlusVibe, or any CSV-based sequencer
- Lint copy before handing drafts to a human

## Steps

1. Install the package if needed: `pip install -e ".[dev]"`.
2. Prefer the offline sample path unless the user asked for live ATS data:
   `python -m cross_border_eor_join run --sample --reset-state`
   Add `--sequencer instantly|smartlead|plusvibe|generic|all` when the user names a sequencer. Default is Instantly.ai.
3. For a custom list, require a companies CSV with `company_name`, `domain`, `hq_country`, `ats_provider`, and `ats_board`.
4. If live APIs are unavailable, pass `--jobs-csv`.
5. If `OPENCORPORATES_API_KEY` is missing, continue. Rows should be `needs_manual_check`.
6. Lint drafts: `python -m cross_border_eor_join lint outputs/email_drafts.csv`
7. Run `pytest -q` after code changes.

## Copy rules

- Share an updated country hiring guide covering employer taxes, local compliance, and first hires without a long subsidiary setup.
- Never write that a job post was seen or that a corporate registry was checked.
- No emoji, no em dashes, no en dashes, no `$` before prices.
- Draft only. Never send email.

## Outputs

- `outputs/cross_border_triggers.csv`
- `outputs/country_breakdown.json`
- `outputs/email_drafts.csv` (Instantly.ai headers by default)
- `outputs/email_drafts_<sequencer>.csv` when `--sequencer all`

Read `CLAUDE.md` for adapter, registry, and CLI details.
