from __future__ import annotations

import re
from dataclasses import dataclass

EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F6FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FAFF"
    "\U00002700-\U000027BF"
    "\U00002600-\U000026FF"
    "]+",
    flags=re.UNICODE,
)
EM_DASH = "\u2014"
EN_DASH = "\u2013"
PRICE_DOLLAR_RE = re.compile(r"\$\s*\d")
FORBIDDEN_PHRASES = (
    "i saw your job post",
    "i saw your job posting",
    "saw your job post",
    "saw your job listing",
    "i checked your corporate registry",
    "checked your corporate registry",
    "i checked the corporate registry",
    "checked the registry",
)


@dataclass(frozen=True)
class LintIssue:
    field: str
    rule: str
    detail: str


def lint_text(text: str, field: str = "body") -> list[LintIssue]:
    issues: list[LintIssue] = []
    if EMOJI_RE.search(text):
        issues.append(LintIssue(field, "emoji", "Copy must not contain emoji"))
    if EM_DASH in text:
        issues.append(LintIssue(field, "em_dash", "Copy must not contain em dashes"))
    if EN_DASH in text:
        issues.append(LintIssue(field, "en_dash", "Copy must not contain en dashes"))
    if PRICE_DOLLAR_RE.search(text):
        issues.append(LintIssue(field, "dollar_price", "Copy must not put $ before prices"))
    lowered = text.lower()
    for phrase in FORBIDDEN_PHRASES:
        if phrase in lowered:
            issues.append(
                LintIssue(field, "surveillance_phrase", f"Copy must not say {phrase!r}")
            )
    return issues


def lint_draft(subject: str, body: str) -> list[LintIssue]:
    return lint_text(subject, "subject") + lint_text(body, "body")


def lint_drafts(rows: list[dict[str, str]]) -> list[tuple[int, LintIssue]]:
    found: list[tuple[int, LintIssue]] = []
    for index, row in enumerate(rows, start=1):
        for issue in lint_draft(row.get("subject", ""), row.get("body", "")):
            found.append((index, issue))
    return found
