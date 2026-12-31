"""Employment records of workers register (SPD GCC 9.4.16).

The Contractor shall keep complete and accurate records of the
employment of workers at the Site, including the name, age,
gender, hours worked, category of skill (skilled, semi-skilled,
unskilled), wages paid to all workers, and whether they are
local labor as specified in GCC 9.4.1; the records are submitted
to the Project Manager on a monthly basis (GCC 9.4.16).

Each entry is one worker in one month.  Skill category and
local-labor status are chosen explicitly, never defaulted;
gender is recorded exactly as typed because the clause gives no
list; no minimum age is invented here.  A second standing record
for the same worker in the same month is refused by name, so
hours and wages are never counted twice.  An absent submitted
date is named not yet submitted; no due day is invented.
Correction and cancel/restore need a written reason and history
is preserved.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import identity_key
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

SKILL_CATEGORIES = {
    "skilled": "skilled",
    "semi_skilled": "semi-skilled",
    "unskilled": "unskilled",
}

LOCAL_STATUSES = {
    "local": "local labor (GCC 9.4.1)",
    "not_local": "not local labor",
}

_CENT = Decimal("0.01")


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "month",
    "worker_name",
    "age",
    "gender_as_recorded",
    "hours_worked",
    "skill_category",
    "wages_paid",
    "currency",
    "local_status",
    "submitted_date",
)


def _month(fields: dict[str, Any]) -> str:
    value = _required(fields, "month")
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", value):
        raise ValueError(
            f"month {value!r} is not YYYY-MM with a real month; GCC 9.4.16 "
            "records are submitted monthly — refused, nothing stored"
        )
    return value


def _age(fields: dict[str, Any]) -> int:
    value = _required(fields, "age")
    if not re.fullmatch(r"[0-9]+", value) or int(value) <= 0:
        raise ValueError(
            f"age {value!r} is not a positive whole number; GCC 9.4.16 "
            "records include the worker's age as typed — refused, nothing stored"
        )
    return int(value)


def _choice(fields: dict[str, Any], name: str, choices: dict[str, str], what: str) -> str:
    value = str(fields.get(name) or "").strip()
    if value not in choices:
        raise ValueError(
            f"{name} must be chosen explicitly as one of {sorted(choices)} "
            f"(got {value!r}); {what} is never guessed — refused, nothing stored"
        )
    return value


def _non_negative(fields: dict[str, Any], name: str) -> Decimal:
    value = parse_decimal(_required(fields, name), name)
    if value < 0:
        raise ValueError(f"{name} {value} is negative — refused, nothing stored")
    return value


def _submitted(fields: dict[str, Any]) -> str:
    raw = str(fields.get("submitted_date") or "").strip()
    return parse_date(raw, "submitted_date") if raw else ""


def _plain(value: Decimal) -> str:
    return format(value.normalize(), "f") if value else "0"


def employment_record_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    submitted = (
        f"submitted to the Project Manager {row['submitted_date']}"
        if row["submitted_date"]
        else "not yet submitted to the Project Manager"
    )
    return (
        f"{row['worker_name']} {row['month']}: {row['hours_worked']} hours, "
        f"{SKILL_CATEGORIES[row['skill_category']]}, wages "
        f"{row['currency']} {row['wages_paid']}, "
        f"{LOCAL_STATUSES[row['local_status']]}; {submitted} — GCC 9.4.16"
    )


def _list_employment_records(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM employment_records WHERE contract_id=? ORDER BY month, reference, id",
            (contract_id,),
        )
    ]


def _get_employment_record(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM employment_records WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    row = _get_employment_record(self, entry_id)
    if not row:
        raise ValueError("employment record not found — nothing changed")
    if row["status"] != "standing":
        raise ValueError(f"entry {row['reference']} is {row['status']} — nothing changed")
    return row


def _check_duplicates(
    self: Store, contract_id: int, reference: str, month: str, worker_name: str, exclude_id: int = 0
) -> None:
    for row in _list_employment_records(self, contract_id):
        if row["id"] == exclude_id:
            continue
        if identity_key(row["reference"]) == identity_key(reference):
            raise ValueError(
                f"entry {reference} is the same entry as recorded "
                f"{row['reference']} (case/space/invisible variants are "
                "one entry) — same reference twice refused, nothing stored"
            )
        if (
            row["status"] == "standing"
            and row["month"] == month
            and identity_key(row["worker_name"]) == identity_key(worker_name)
        ):
            raise ValueError(
                f"{worker_name} already has a standing employment record "
                f"for {month}: {row['reference']} ({row['worker_name']}); "
                "a second record would count the same hours and wages "
                "twice — refused, nothing stored"
            )


@archived_guard("contract", "create_employment_record")
def _create_employment_record(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        month = _month(fields)
        worker_name = _required(fields, "worker_name")
        age = _age(fields)
        gender = _required(fields, "gender_as_recorded")
        hours = _non_negative(fields, "hours_worked")
        skill = _choice(fields, "skill_category", SKILL_CATEGORIES, "the category of skill")
        wages = _non_negative(fields, "wages_paid")
        currency = _required(fields, "currency")
        local_status = _choice(fields, "local_status", LOCAL_STATUSES, "whether the worker is local labor")
        submitted_date = _submitted(fields)
        _check_duplicates(self, contract_id, reference, month, worker_name)
        return insert_entry(
            self.conn,
            "employment_records",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                month,
                worker_name,
                age,
                gender,
                _plain(hours),
                skill,
                _plain(wages),
                currency,
                local_status,
                submitted_date,
                f"{worker_name} {month} age {age} {gender}, {_plain(hours)} hours, "
                f"{skill}, wages {currency} {_plain(wages)}, {local_status}, "
                f"submitted {submitted_date or 'not yet'}",
            ),
        )


@archived_guard("employment_record", "correct_employment_record")
def _correct_employment_record(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        hours = _non_negative(fields, "hours_worked")
        wages = _non_negative(fields, "wages_paid")
        local_status = _choice(fields, "local_status", LOCAL_STATUSES, "whether the worker is local labor")
        submitted_date = _submitted(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected (was {row['hours_worked']} hours, "
            f"wages {row['currency']} {row['wages_paid']}, {row['local_status']}, "
            f"submitted {row['submitted_date'] or 'not yet'}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "employment_records",
            ("hours_worked", "wages_paid", "local_status", "submitted_date", "history"),
            (_plain(hours), _plain(wages), local_status, submitted_date, history),
            entry_id,
        )


@archived_guard("employment_record", "set_employment_record_status")
def _set_employment_record_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_employment_record(self, entry_id)
        if not row:
            raise ValueError("employment record not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"entry {row['reference']} is {row['status']}; it cannot move to {status} from there — nothing changed"
            )
        if status == "standing":
            _check_duplicates(self, row["contract_id"], row["reference"], row["month"], row["worker_name"], entry_id)
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "employment_records", ("status", "history"), (status, history), entry_id)


def _employment_record_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_employment_records(self, contract_id) if r["status"] == "standing"]
    groups: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        key = (row["month"], row["currency"])
        group = groups.setdefault(
            key,
            {
                "month": row["month"],
                "currency": row["currency"],
                "workers": 0,
                "hours": Decimal("0"),
                "wages": Decimal("0"),
                "local_wages": Decimal("0"),
            },
        )
        group["workers"] += 1
        group["hours"] += Decimal(row["hours_worked"])
        group["wages"] += Decimal(row["wages_paid"])
        if row["local_status"] == "local":
            group["local_wages"] += Decimal(row["wages_paid"])
    by_month_currency = []
    for key in sorted(groups):
        group = groups[key]
        group["local_share_percent"] = (
            (group["local_wages"] * 100 / group["wages"]).quantize(_CENT, rounding=ROUND_HALF_UP)
            if group["wages"]
            else None
        )
        by_month_currency.append(group)
    return {
        "standing": len(rows),
        "submitted": sum(1 for r in rows if r["submitted_date"]),
        "not_yet_submitted": sum(1 for r in rows if not r["submitted_date"]),
        "local": sum(1 for r in rows if r["local_status"] == "local"),
        "not_local": sum(1 for r in rows if r["local_status"] != "local"),
        "hours": sum((Decimal(r["hours_worked"]) for r in rows), Decimal("0")),
        "by_month_currency": by_month_currency,
    }
