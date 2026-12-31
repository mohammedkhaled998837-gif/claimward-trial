"""Monthly claim calendar: submission, certification, payment dates.

The monthly statement, its certification and payment are the GCC
44/45 chain of the World Bank Small Works SPD cited in the README.
How many days each step may take is written in the contract, so the
engineer writes the three day counts for every month: the program
invents no period and preselects nothing, and a blank count is
refused by name.  Submission is due that many days after the period
end, certification that many days after the submission due date,
payment that many days after the certification due date.  Actual
dates are recorded as they happen; a blank actual means not yet,
never a guessed date.  Overdue is judged only at an as-of date the
user enters.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, recorded_date_field
from .store_identity import present
from .store_register import get_entry, insert_entry, list_entries

if TYPE_CHECKING:
    from .store import Store

_MONTH = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
_DAY = re.compile(r"^\d{1,18}$")
_MAX_DAYS = 36500
_MILESTONES = ("submission", "certification", "payment")


ENTRY_FIELDS = (
    "month",
    "period_end",
    "submission_days",
    "certification_days",
    "payment_days",
    "actual_submitted",
    "actual_certified",
    "actual_paid",
)


def _month(fields: dict[str, Any]) -> str:
    month = str(fields.get("month") or "").strip()
    match = _MONTH.match(month)
    if not match or match.group(1) == "0000":
        raise ValueError(f"month {month!r} must be written YYYY-MM — refused, nothing stored")
    return month


_date = recorded_date_field


def _days(fields: dict[str, Any], name: str) -> int:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required — write the days as the contract states; refused, nothing stored")
    if not _DAY.match(raw):
        raise ValueError(f"{name} {raw!r} must be a whole number of days — refused, nothing stored")
    value = int(raw)
    if value > _MAX_DAYS:
        raise ValueError(f"{name} {value} is more than {_MAX_DAYS} days — refused, nothing stored")
    return value


_reason = reason_text


def _validated(fields: dict[str, Any]) -> dict[str, Any]:
    month = _month(fields)
    period_end = _date(fields, "period_end", required=True)
    period_end = present(period_end, "period_end")
    if period_end.strftime("%Y-%m") != month:
        raise ValueError(f"period_end {period_end} is not in month {month} — refused, nothing stored")
    values: dict[str, Any] = {
        "month": month,
        "period_end": period_end.isoformat(),
        "submission_days": _days(fields, "submission_days"),
        "certification_days": _days(fields, "certification_days"),
        "payment_days": _days(fields, "payment_days"),
    }
    total_days = values["submission_days"] + values["certification_days"] + values["payment_days"]
    if period_end.toordinal() + total_days > date.max.toordinal():
        raise ValueError(
            f"period_end {period_end} plus {total_days} days runs past 9999-12-31, "
            "the last date that can be shown — refused, nothing stored"
        )
    actuals = {
        "actual_submitted": _date(fields, "actual_submitted", required=False),
        "actual_certified": _date(fields, "actual_certified", required=False),
        "actual_paid": _date(fields, "actual_paid", required=False),
    }
    submitted = actuals["actual_submitted"]
    if submitted is not None and submitted < period_end:
        raise ValueError(f"actual_submitted {submitted} is before period_end {period_end} — refused, nothing stored")
    previous: date | None = None
    previous_name = ""
    for name, actual in actuals.items():
        if actual is not None and previous is not None and actual < previous:
            raise ValueError(f"{name} {actual} is before {previous_name} {previous} — refused, nothing stored")
        if actual is not None:
            previous, previous_name = actual, name
        values[name] = actual.isoformat() if actual else None
    return values


def _decorate(row: dict[str, Any]) -> dict[str, Any]:
    due = date.fromisoformat(row["period_end"]) + timedelta(days=row["submission_days"])
    row["submission_due"] = due.isoformat()
    due = due + timedelta(days=row["certification_days"])
    row["certification_due"] = due.isoformat()
    due = due + timedelta(days=row["payment_days"])
    row["payment_due"] = due.isoformat()
    for milestone, actual_name in (
        ("submission", "actual_submitted"),
        ("certification", "actual_certified"),
        ("payment", "actual_paid"),
    ):
        actual = row[actual_name]
        row[f"{milestone}_late_days"] = (
            (date.fromisoformat(actual) - date.fromisoformat(row[f"{milestone}_due"])).days if actual else None
        )
    return row


def _list_claim_calendar(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [_decorate(row) for row in list_entries(self.conn, "claim_calendar_months", contract_id, "month")]


def _get_claim_calendar(self: Store, record_id: int) -> dict[str, Any] | None:
    row = get_entry(self.conn, "claim_calendar_months", record_id)
    return _decorate(row) if row else None


def _standing_month(self: Store, contract_id: int, month: str, exclude_id: int = 0) -> bool:
    return any(
        r["month"] == month and r["status"] == "standing" and r["id"] != exclude_id
        for r in _list_claim_calendar(self, contract_id)
    )


@archived_guard("contract", "create_claim_calendar")
def _create_claim_calendar(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        values = _validated(fields)
        if _standing_month(self, contract_id, values["month"]):
            raise ValueError(
                f"claim calendar for {values['month']} is already recorded standing — "
                "same month twice refused, nothing stored; correct it instead"
            )
        return insert_entry(
            self.conn,
            "claim_calendar_months",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                values["month"],
                values["period_end"],
                values["submission_days"],
                values["certification_days"],
                values["payment_days"],
                values["actual_submitted"],
                values["actual_certified"],
                values["actual_paid"],
                f"recorded {values['month']} period end {values['period_end']},"
                f" days {values['submission_days']}/{values['certification_days']}"
                f"/{values['payment_days']}",
            ),
        )


@archived_guard("claim_calendar", "correct_claim_calendar")
def _correct_claim_calendar(self: Store, record_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_claim_calendar(self, record_id)
        if not row:
            raise ValueError("claim calendar record not found — nothing changed")
        reason = _reason(str(fields.get("reason") or ""))
        if row["status"] != "standing":
            raise ValueError(f"claim calendar {row['month']} is {row['status']}; it cannot be corrected")
        values = _validated({**fields, "month": row["month"]})
        history = (
            row["history"] + f"\ncorrected period end {row['period_end']} -> {values['period_end']},"
            f" days {row['submission_days']}/{row['certification_days']}/{row['payment_days']}"
            f" -> {values['submission_days']}/{values['certification_days']}"
            f"/{values['payment_days']}, actuals {row['actual_submitted']}"
            f"/{row['actual_certified']}/{row['actual_paid']}"
            f" -> {values['actual_submitted']}/{values['actual_certified']}"
            f"/{values['actual_paid']}: {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE claim_calendar_months SET period_end=?, submission_days=?,"
            " certification_days=?, payment_days=?, actual_submitted=?,"
            " actual_certified=?, actual_paid=?, history=? WHERE id=?",
            (
                values["period_end"],
                values["submission_days"],
                values["certification_days"],
                values["payment_days"],
                values["actual_submitted"],
                values["actual_certified"],
                values["actual_paid"],
                history,
                record_id,
            ),
        )
        self.conn.commit()


@archived_guard("claim_calendar", "set_claim_calendar_status")
def _set_claim_calendar_status(self: Store, record_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_claim_calendar(self, record_id)
        if not row:
            raise ValueError("claim calendar record not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"claim calendar {row['month']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        if status == "standing" and _standing_month(self, row["contract_id"], row["month"], exclude_id=record_id):
            raise ValueError(
                f"claim calendar for {row['month']} is already recorded standing — "
                "restoring would count the month twice; nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        self.conn.execute(
            "UPDATE claim_calendar_months SET status=?, history=? WHERE id=?",
            (status, history, record_id),
        )
        self.conn.commit()


def _claim_calendar_totals(self: Store, contract_id: int, as_of: str | None = None) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "cancelled": 0,
        "overdue": [],
        "next_due": None,
    }
    as_of_date = date.fromisoformat(as_of) if as_of else None
    for row in _list_claim_calendar(self, contract_id):
        if row["status"] != "standing":
            totals["cancelled"] += 1
            continue
        totals["standing"] += 1
        for milestone, actual_name in (
            ("submission", "actual_submitted"),
            ("certification", "actual_certified"),
            ("payment", "actual_paid"),
        ):
            if row[actual_name]:
                continue
            due = row[f"{milestone}_due"]
            if totals["next_due"] is None or due < totals["next_due"][2]:
                totals["next_due"] = (row["month"], milestone, due)
            if as_of_date is not None and date.fromisoformat(due) < as_of_date:
                totals["overdue"].append((row["month"], milestone, (as_of_date - date.fromisoformat(due)).days))
            break
    return totals
