"""Final account checklist items, in closing order."""

from __future__ import annotations

import calendar
from collections.abc import Mapping
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

# Final account checklist (design docs/price-claims-payment.md section 4).
# Sources: SPD GCC 59/58/50/51/53; FAR 52.232-5 final payment/release.
FINAL_CHECKLIST_ITEMS = (
    (
        "quantities",
        "Final quantities for all items, BOQ overruns and GCC 41 flags resolved",
        "Final measured quantities; BOQ overruns and GCC 41 flags resolved",
    ),
    (
        "variations",
        "Variations: approved with their money, unapproved at zero with their status",
        "Variations: approved in money, unapproved listed at zero with status",
    ),
    (
        "price_adjustment",
        "Final indices and index corrections settled, or no price adjustment in the contract",
        "Final price indices and index corrections settled, or no price adjustment",
    ),
    (
        "claim_events",
        "All claims decided, certified prolongation counted once, and rejected ones shown",
        "Claim events decided; certified prolongation once; rejected listed",
    ),
    (
        "delay",
        "Completion certificate, extensions of time, cumulative delay damages with cap and corrections",
        "Completion certificate, EOTs, cumulative capped delay damages, corrections",
    ),
    (
        "taking_over",
        "Employer taking over Site and Works, with evidence and its date "
        "(GCC 58.1: within 7 days of the completion certificate)",
        "Employer taking over Site and Works, evidence and date (GCC 58.1: within seven days of the completion certificate)",
    ),
    (
        "advance",
        "Advance fully recovered (balance 0.00) or repayment recorded",
        "Advance fully recovered (balance 0.00 shown) or repayment recorded",
    ),
    (
        "retention",
        "Retention: half at completion, condition and date of the second half, and any substitute guarantee",
        "Retention halves, second-half condition/date, guarantee substitution",
    ),
    (
        "deductions",
        "All deductions with their reason and resolution",
        "Deductions each with reason and resolution",
    ),
    (
        "payments",
        "Payments ledger: certified = paid + balance, and late interest settled or waived with a record",
        "Payments ledger identity; overdue interest settled or waived with record",
    ),
    (
        "final_account",
        "Final account submission date and PM response (certificate or schedule of corrections)",
        "Final account submitted date; PM certificate or schedule of corrections",
    ),
    ("release", "Release/waiver documents recorded", "Release/waiver documents recorded"),
    (
        "closing_numbers",
        "Closing numbers printed: final contract value, certified, paid, balance, "
        "retention held and its release condition",
        "Closing numbers printed with retention still held and release condition",
    ),
)
FINAL_CHECKLIST_KEYS = tuple(k for k, _, _ in FINAL_CHECKLIST_ITEMS)


def taking_over_deadline(certificate_date: str) -> date | None:
    """SPD GCC 58.1: employer takes over within seven days.

    Counted from the recorded completion certificate date; without
    that recorded date no deadline is invented and ``None`` returns.
    """
    if not certificate_date:
        return None
    return date.fromisoformat(certificate_date) + timedelta(days=7)


def defects_period_end(contract: Mapping[str, Any], certificate_date: str) -> date | None:
    """End of the defects liability period from the completion certificate.

    The PCC for SPD GCC 38.1 states the period as an exact number of
    days, so a recorded ``defects_liability_days`` is added day for day.
    Contracts recorded before exact days existed carry whole months;
    that recorded value is used as calendar months and is never
    converted to days by the program.  Neither recorded: no date is
    invented and ``None`` is returned.
    """
    if not certificate_date:
        return None
    start = date.fromisoformat(certificate_date)
    days = contract.get("defects_liability_days")
    if days not in (None, ""):
        return start + timedelta(days=int(Decimal(str(days))))
    months = contract.get("defects_liability_months")
    if months in (None, ""):
        return None
    month = start.month + int(Decimal(str(months)))
    year = start.year + (month - 1) // 12
    month = (month - 1) % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def defects_period_label(contract: Mapping[str, Any]) -> str:
    """The recorded period exactly as entered: PCC days, else months."""
    days = contract.get("defects_liability_days")
    if days not in (None, ""):
        return f"{int(Decimal(str(days)))} days"
    months = contract.get("defects_liability_months")
    if months not in (None, ""):
        return f"{int(Decimal(str(months)))} months"
    return ""
