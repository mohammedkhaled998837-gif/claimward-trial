"""Gender metric register (SPD Appendix B(h)).

Progress reports include gender (for expats and locals
separately): number of female workers, percentage of
workforce, gender issues raised and dealt with
(cross-reference grievances or other sections as needed)
(Appendix B(h)).

Each entry is one workforce group in one reporting period:
the reference and reporting period are recorded as typed;
the group is chosen explicitly as expats or locals, never
defaulted, because the metric is for expats and locals
separately.  Total workers is a typed whole number at
least 1 and female workers a typed whole number, zero
allowed, never above the total (refused named).  The
percentage of workforce is computed female divided by
total times 100 from the typed counts and shown to two
decimals; the counts are exact and nothing is invented.
Issues state is explicit, never defaulted: dealt carries
the gender issues raised and how they were dealt with as
typed, cross-referencing grievances or other sections as
needed as typed; not_yet carries the issues raised as
typed and is named dealing not yet recorded against
Appendix B(h), the metric states no period and none is
invented; none carries no text and is named no gender
issues raised.  Correction of the counts and state and
cancel/restore need a written reason and history is
preserved.  Percentages are per group and are never mixed
across expats and locals.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING, Any

from .store_fields import reason_text, required_field, whole_field
from .store_identity import reason_too_long
from .store_register import (
    insert_metric_entry,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
    update_metric_entry,
)

if TYPE_CHECKING:
    from .store import Store

_GROUPS = ("expats", "locals")
_ISSUE_STATES = ("dealt", "not_yet", "none")


_required = required_field


_reason = reason_text


_count = whole_field


def _percent(female: int, total: int) -> str:
    if not total:
        return "0.00"
    percent = (Decimal(female) * 100 / Decimal(total)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return format(percent, "f")


def _metric(fields: dict[str, Any]) -> dict[str, Any]:
    group = str(fields.get("workforce_group") or "").strip()
    if group not in _GROUPS:
        raise ValueError(
            f"workforce_group must be chosen explicitly as expats "
            f"or locals (got {group!r}); the gender metric is for "
            "expats and locals separately (Appendix B(h)) and the "
            "group is never assumed — refused, nothing stored"
        )
    total = _count(fields, "total_workers")
    if total < 1:
        raise ValueError(
            f"total_workers {total} is below 1; a gender metric "
            "record names at least one worker — refused, nothing stored"
        )
    female = _count(fields, "female_workers")
    if female > total:
        raise ValueError(
            f"female_workers {female} is above total_workers "
            f"{total}; female workers cannot exceed the workforce "
            "(Appendix B(h)) — refused, nothing stored"
        )
    issues_state = str(fields.get("issues_state") or "").strip()
    if issues_state not in _ISSUE_STATES:
        raise ValueError(
            f"issues_state must be chosen explicitly as dealt, "
            f"not_yet or none (got {issues_state!r}); the gender "
            "issues standing is never assumed — refused, nothing stored"
        )
    issues = str(fields.get("issues_text") or "").strip()
    if issues_state == "none":
        if issues:
            raise ValueError(
                "none carries no issues_text; name it dealt or not_yet, or clear the text — refused, nothing stored"
            )
    else:
        if not issues:
            raise ValueError(
                f"{issues_state} requires the gender issues raised "
                "as typed (cross-reference grievances or other "
                "sections as needed) — refused, nothing stored"
            )
        too_long = reason_too_long("issues_text", issues)
        if too_long:
            raise ValueError(too_long)
    return {
        "workforce_group": group,
        "total_workers": total,
        "female_workers": female,
        "issues_state": issues_state,
        "issues_text": issues,
    }


def gender_metric_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = (
        f"{row['reference']} {row['reporting_period']}: "
        f"{row['female_workers']} female workers of "
        f"{row['total_workers']} {row['workforce_group']} "
        f"({_percent(row['female_workers'], row['total_workers'])}% of workforce)"
    )
    if row["issues_state"] == "dealt":
        return f"{head} — gender issues raised and dealt with: {row['issues_text']} (Appendix B(h))"
    if row["issues_state"] == "not_yet":
        return f"{head} — gender issues raised: {row['issues_text']} — dealing not yet recorded against Appendix B(h)"
    return f"{head} — no gender issues raised (Appendix B(h))"


def _list_gender_metric(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM gender_metric WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_gender_metric(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM gender_metric WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_gender_metric(self, entry_id), "gender metric")


_COLUMNS = (
    "workforce_group",
    "total_workers",
    "female_workers",
    "issues_state",
    "issues_text",
)


def _create_gender_metric(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        metric = _metric(fields)
        refuse_duplicate_reference(_list_gender_metric(self, contract_id), reference)
        history = (
            f"period {reporting_period}; group {metric['workforce_group']}; "
            f"female {metric['female_workers']} of {metric['total_workers']}; "
            f"issues {metric['issues_state']}"
        )
        return insert_metric_entry(
            self.conn, "gender_metric", contract_id, reference, reporting_period, _COLUMNS, metric, history
        )


def _correct_gender_metric(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        metric = _metric(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected female {row['female_workers']}->{metric['female_workers']} "
            f"of {row['total_workers']}->{metric['total_workers']}, "
            f"group (was {row['workforce_group']}), "
            f"issues (was {row['issues_state']}): {reason}"
        ).strip()
        update_metric_entry(self.conn, "gender_metric", _COLUMNS, metric, history, entry_id)


def _set_gender_metric_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "gender_metric", _get_gender_metric(self, entry_id), status, reason, "gender metric"
        )


def _gender_metric_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_gender_metric(self, contract_id) if r["status"] == "standing"]
    expats = [r for r in rows if r["workforce_group"] == "expats"]
    locals_ = [r for r in rows if r["workforce_group"] == "locals"]
    expat_female = sum(r["female_workers"] for r in expats)
    expat_total = sum(r["total_workers"] for r in expats)
    local_female = sum(r["female_workers"] for r in locals_)
    local_total = sum(r["total_workers"] for r in locals_)
    return {
        "standing": len(rows),
        "expat_female": expat_female,
        "expat_total": expat_total,
        "expat_percent": _percent(expat_female, expat_total),
        "local_female": local_female,
        "local_total": local_total,
        "local_percent": _percent(local_female, local_total),
        "dealt": sum(1 for r in rows if r["issues_state"] == "dealt"),
        "not_yet": sum(1 for r in rows if r["issues_state"] == "not_yet"),
        "none": sum(1 for r in rows if r["issues_state"] == "none"),
    }
