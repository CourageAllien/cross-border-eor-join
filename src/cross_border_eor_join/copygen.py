from __future__ import annotations

from cross_border_eor_join.countries import country_display_name
from cross_border_eor_join.envutil import env
from cross_border_eor_join.linter import lint_draft
from cross_border_eor_join.models import ENTITY_EXISTS, Trigger


def draft_email(trigger: Trigger) -> dict[str, str] | None:
    """Return a sequencer-ready draft, or None when outreach is not appropriate."""
    if trigger.entity_status == ENTITY_EXISTS:
        return None

    country = trigger.target_country_name
    spoken = country_display_name(trigger.target_country)
    first = trigger.contact_first_name or "there"
    sender = env("SENDER_NAME", "Alex")
    company = trigger.company_name

    subject = f"Updated {country} hiring guide"
    body = (
        f"Hi {first},\n\n"
        f"I put together an updated hiring guide for {spoken} covering employer taxes, "
        f"local compliance, and how teams onboard their first few hires there without "
        f"spending months setting up a local subsidiary.\n\n"
        f"If {company} is adding people in {spoken}, I can send the guide over.\n\n"
        f"Best,\n{sender}"
    )
    issues = lint_draft(subject, body)
    if issues:
        details = "; ".join(f"{issue.field}:{issue.rule}" for issue in issues)
        raise ValueError(f"Generated copy failed lint: {details}")

    return {
        "email": trigger.contact_email,
        "first_name": trigger.contact_first_name,
        "last_name": trigger.contact_last_name,
        "company_name": trigger.company_name,
        "domain": trigger.domain,
        "website": f"https://{trigger.domain}" if trigger.domain else "",
        "hq_country": trigger.hq_country,
        "target_country": trigger.target_country,
        "target_country_name": country,
        "entity_status": trigger.entity_status,
        "role_count": str(trigger.role_count),
        "sample_roles": trigger.sample_roles,
        "subject": subject,
        "body": body,
        "custom_target_country": country,
        "custom_hq_country": trigger.hq_country,
    }
