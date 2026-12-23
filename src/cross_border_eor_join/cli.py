from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from cross_border_eor_join.envutil import load_dotenv
from cross_border_eor_join.linter import lint_drafts
from cross_border_eor_join.pipeline import PipelineConfig, run_pipeline
from cross_border_eor_join.sequencers import DEFAULT_SEQUENCER, SEQUENCER_CHOICES


def _data_file(name: str) -> Path:
    cwd_candidate = Path("data") / name
    if cwd_candidate.exists():
        return cwd_candidate
    repo_candidate = Path(__file__).resolve().parents[2] / "data" / name
    return repo_candidate if repo_candidate.exists() else cwd_candidate


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cross-border-eor-join",
        description=(
            "Find companies hiring outside their HQ country, check for a local legal entity, "
            "and draft country-specific EOR emails. Drafts only; never sends."
        ),
    )
    sub = parser.add_subparsers(dest="command")

    run = sub.add_parser("run", help="Run the join pipeline and write outputs")
    run.add_argument("--companies", type=Path, default=None, help="Target companies CSV")
    run.add_argument("--jobs-csv", type=Path, default=None, help="Offline or custom job feed CSV")
    run.add_argument(
        "--sample",
        action="store_true",
        help="Use bundled sample companies, jobs, and registry fixtures",
    )
    run.add_argument("--output-dir", type=Path, default=Path("outputs"))
    run.add_argument("--state-db", type=Path, default=Path("state/seen.db"))
    run.add_argument("--registry-fixture", type=Path, default=None)
    run.add_argument("--include-seen", action="store_true", help="Re-emit previously seen triggers")
    run.add_argument("--reset-state", action="store_true", help="Clear the SQLite seen cache first")
    run.add_argument(
        "--sequencer",
        choices=SEQUENCER_CHOICES,
        default=DEFAULT_SEQUENCER,
        help=(
            "Draft CSV format: instantly (default), smartlead, plusvibe, generic, "
            "or all to write each format"
        ),
    )
    run.add_argument("--env-file", type=Path, default=Path(".env"))

    lint = sub.add_parser("lint", help="Lint email draft CSV files")
    lint.add_argument("path", type=Path, nargs="?", default=Path("outputs/email_drafts.csv"))

    return parser


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = build_parser()
    raw = list(sys.argv[1:] if argv is None else argv)
    if not raw or raw[0] not in {"run", "lint", "-h", "--help"}:
        raw = ["run", *raw]
    args = parser.parse_args(raw)
    if args.command == "lint":
        return _lint_command(args.path)
    return _run_command(args)


def _run_command(args: argparse.Namespace) -> int:
    load_dotenv(args.env_file)
    companies = args.companies or _data_file("sample_companies.csv")
    jobs_csv = args.jobs_csv
    registry_fixture = args.registry_fixture
    if args.sample:
        companies = _data_file("sample_companies.csv")
        jobs_csv = jobs_csv or _data_file("sample_jobs.csv")
        registry_fixture = registry_fixture or _data_file("sample_registry.json")

    config = PipelineConfig(
        companies_csv=companies,
        jobs_csv=jobs_csv,
        output_dir=args.output_dir,
        state_db=args.state_db,
        registry_fixture=registry_fixture,
        include_seen=args.include_seen,
        reset_state=args.reset_state,
        sequencer=args.sequencer,
    )
    result = run_pipeline(config)
    print(
        f"Fetched {result.jobs_fetched} jobs, "
        f"kept {result.cross_border_roles} cross-border roles, "
        f"wrote {len(result.triggers)} triggers and {len(result.drafts)} drafts "
        f"({result.skipped_seen} previously seen skipped)."
    )
    print(f"Sequencer: {args.sequencer}")
    print(f"Outputs: {args.output_dir / 'cross_border_triggers.csv'}")
    print(f"         {args.output_dir / 'country_breakdown.json'}")
    for path in result.draft_files:
        print(f"         {path}")
    return 0


def _lint_command(path: Path) -> int:
    if not path.is_file():
        print(f"Draft file not found: {path}", file=sys.stderr)
        return 1
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    issues = lint_drafts(rows)
    if not issues:
        print(f"Copy linter passed for {len(rows)} drafts in {path}")
        return 0
    for index, issue in issues:
        print(f"row {index} {issue.field} [{issue.rule}]: {issue.detail}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
