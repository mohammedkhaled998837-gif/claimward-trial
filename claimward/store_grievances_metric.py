"""Grievances list register (SPD Appendix B(k)).

Progress reports include grievances: list new grievances
(e.g. number of allegations of SEA and SH) received in the
reporting period and number of unresolved past grievances
by date received, complainant's age and sex, how received,
to whom referred to for action, resolution and date (if
completed), data resolution reported to complainant, any
required follow-up; (i) worker grievances, (ii) community
grievances (Appendix B(k)).

Each entry is one grievance: the reference, reporting
period, date received, complainant sex, how received and
referred to are recorded as typed; category is explicit
worker or community and allegation is explicit SEA/SH or
not SEA/SH, never defaulted; complainant age is a typed
whole number, zero allowed, negative or non-whole refused
named.  Resolution state is explicit: resolved carries
the resolution as typed, a valid resolution date not
before the date received and the date the resolution was
reported to the complainant not before the resolution
date; unresolved carries no resolution, resolution date
or reported date and is named unresolved against
Appendix B(k), no date is invented.  Follow-up state is
explicit: required carries the follow-up as typed; none
carries no text and is named no follow-up required.
Correction and cancel/restore need a written reason and
history is preserved.  No complainant name is recorded.
"""

from __future__ import annotations

from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import choice_field, reason_text, required_field, text_field, whole_field
from .store_register import (
    insert_metric_entry,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
    update_metric_entry,
)

if TYPE_CHECKING:
    from .store import Store

_CATEGORIES = ("worker", "community")
_ALLEGATIONS = ("sea_sh", "not_sea_sh")
_RESOLUTIONS = ("resolved", "unresolved")
_FOLLOW_UPS = ("required", "none")


_required = required_field


_long = text_field


_reason = reason_text


_choice = partial(choice_field, style="tuple_or_assumed")


_whole = whole_field


def _valid_date(fields: dict[str, Any], name: str) -> date:
    value = str(fields.get(name) or "").strip()
    if not value:
        raise ValueError(f"{name} is required — refused, nothing stored")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{name} {value!r} is not a valid date — refused, nothing stored") from None


def _metric(fields: dict[str, Any]) -> dict[str, Any]:
    category = _choice(fields, "category", _CATEGORIES)
    allegation = _choice(fields, "allegation_state", _ALLEGATIONS)
    received = _valid_date(fields, "date_received")
    age = _whole(fields, "complainant_age")
    sex = _required(fields, "complainant_sex")
    how_received = _required(fields, "how_received")
    referred_to = _required(fields, "referred_to")
    resolution_state = _choice(fields, "resolution_state", _RESOLUTIONS)
    resolution = str(fields.get("resolution") or "").strip()
    resolution_date = str(fields.get("resolution_date") or "").strip()
    reported_date = str(fields.get("reported_to_complainant_date") or "").strip()
    if resolution_state == "resolved":
        resolution = _long(fields, "resolution")
        resolved_on = _valid_date(fields, "resolution_date")
        if resolved_on < received:
            raise ValueError(
                "resolution_date is before date_received; a grievance "
                "cannot be resolved before it was received — refused, nothing stored"
            )
        reported_on = _valid_date(fields, "reported_to_complainant_date")
        if reported_on < resolved_on:
            raise ValueError(
                "reported_to_complainant_date is before resolution_date; "
                "the resolution cannot be reported before it exists — refused, nothing stored"
            )
    else:
        if resolution:
            raise ValueError(
                "unresolved carries no resolution; name it resolved with "
                "the resolution and dates, or clear it — refused, nothing stored"
            )
        if resolution_date:
            raise ValueError(
                "unresolved carries no resolution_date; name it resolved, or clear the date — refused, nothing stored"
            )
        if reported_date:
            raise ValueError(
                "unresolved carries no reported_to_complainant_date; "
                "name it resolved, or clear the date — refused, nothing stored"
            )
    follow_up_state = _choice(fields, "follow_up_state", _FOLLOW_UPS)
    follow_up = str(fields.get("follow_up") or "").strip()
    if follow_up_state == "required":
        follow_up = _long(fields, "follow_up")
    elif follow_up:
        raise ValueError(
            "follow_up_state none carries no follow_up text; name it "
            "required, or clear the text — refused, nothing stored"
        )
    return {
        "category": category,
        "allegation_state": allegation,
        "date_received": received.isoformat(),
        "complainant_age": age,
        "complainant_sex": sex,
        "how_received": how_received,
        "referred_to": referred_to,
        "resolution_state": resolution_state,
        "resolution": resolution,
        "resolution_date": resolution_date,
        "reported_to_complainant_date": reported_date,
        "follow_up_state": follow_up_state,
        "follow_up": follow_up,
    }


def grievances_metric_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    allegation = "SEA/SH allegation" if row["allegation_state"] == "sea_sh" else "not a SEA/SH allegation"
    head = (
        f"{row['reference']} {row['reporting_period']}: {row['category']} grievance, "
        f"{allegation}, received {row['date_received']} via {row['how_received']}, "
        f"complainant age {row['complainant_age']} sex {row['complainant_sex']}, "
        f"referred to {row['referred_to']}"
    )
    if row["resolution_state"] == "resolved":
        standing = (
            f"{head} — resolved {row['resolution_date']}, reported to "
            f"complainant {row['reported_to_complainant_date']} (Appendix B(k))"
        )
    else:
        standing = f"{head} — unresolved against Appendix B(k)"
    if row["follow_up_state"] == "required":
        return f"{standing}; follow-up required: {row['follow_up']}"
    return f"{standing}; no follow-up required"


def _list_grievances_metric(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM grievances_metric WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_grievances_metric(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM grievances_metric WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_grievances_metric(self, entry_id), "grievances list")


_COLUMNS = (
    "category",
    "allegation_state",
    "date_received",
    "complainant_age",
    "complainant_sex",
    "how_received",
    "referred_to",
    "resolution_state",
    "resolution",
    "resolution_date",
    "reported_to_complainant_date",
    "follow_up_state",
    "follow_up",
)


def _create_grievances_metric(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        metric = _metric(fields)
        refuse_duplicate_reference(_list_grievances_metric(self, contract_id), reference)
        history = (
            f"period {reporting_period}; {metric['category']} grievance; "
            f"allegation {metric['allegation_state']}; received {metric['date_received']}; "
            f"resolution {metric['resolution_state']}; follow-up {metric['follow_up_state']}"
        )
        return insert_metric_entry(
            self.conn, "grievances_metric", contract_id, reference, reporting_period, _COLUMNS, metric, history
        )


def _correct_grievances_metric(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        metric = _metric(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected category {row['category']}->{metric['category']}, "
            f"allegation {row['allegation_state']}->{metric['allegation_state']}, "
            f"resolution (was {row['resolution_state']})->{metric['resolution_state']}, "
            f"follow-up {row['follow_up_state']}->{metric['follow_up_state']}: {reason}"
        ).strip()
        update_metric_entry(self.conn, "grievances_metric", _COLUMNS, metric, history, entry_id)


def _set_grievances_metric_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "grievances_metric", _get_grievances_metric(self, entry_id), status, reason, "grievances list"
        )


def _grievances_metric_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_grievances_metric(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "worker": sum(1 for r in rows if r["category"] == "worker"),
        "community": sum(1 for r in rows if r["category"] == "community"),
        "sea_sh": sum(1 for r in rows if r["allegation_state"] == "sea_sh"),
        "resolved": sum(1 for r in rows if r["resolution_state"] == "resolved"),
        "unresolved": sum(1 for r in rows if r["resolution_state"] == "unresolved"),
    }
