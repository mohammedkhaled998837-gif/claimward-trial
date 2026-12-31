"""Archaeological and geological findings register (SPD GCC 19.1).

Fossils, coins, articles of value or antiquity, structures, and
other remains or items of geological, archaeological,
paleontological, historical, architectural or religious interest
found on the Site are placed under the care and custody of the
Employer.  The Contractor takes reasonable precautions including
fencing-off the area, notifies the Project Manager as soon as
practicable after discovery, and carries out the Project
Manager's instructions for dealing with the finding.  The
register records each finding exactly as found — its kind and
whether the area is fenced are chosen explicitly, never
defaulted — and the notification, PM instruction, and Employer
custody facts as they happen.  A finding with no notification yet
is named awaiting PM notification and its waiting days are
judged only at a chosen as-of date.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import get_entry, insert_entry, list_entries

if TYPE_CHECKING:
    from .store import Store

KINDS = {
    "fossil": "fossil",
    "coin_or_antiquity": "coin / article of value or antiquity",
    "structure": "structure or group of structures",
    "other_interest": "other remains/item of interest",
}

# fact -> (date column, reference column or None, label)
_FACTS = {
    "notification": ("notification_date", None, "PM notification"),
    "instruction": ("instruction_date", "instruction_reference", "PM instruction"),
    "custody": ("custody_date", "custody_reference", "Employer custody"),
}


_required = required_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "discovery_date",
    "kind",
    "description",
    "fenced",
)


def _list_site_findings(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "site_findings", contract_id, "discovery_date")


def _get_site_finding(self: Store, finding_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "site_findings", finding_id)


@archived_guard("contract", "create_site_finding")
def _create_site_finding(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        discovery_date = _date(fields, "discovery_date")
        kind = str(fields.get("kind") or "").strip()
        if kind not in KINDS:
            raise ValueError(
                f"kind must be chosen explicitly as one of {sorted(KINDS)} (got {kind!r}) — refused, nothing stored"
            )
        description = _required(fields, "description")
        fenced = str(fields.get("fenced") or "").strip()
        if fenced not in ("yes", "no"):
            raise ValueError(
                f"fenced must be chosen explicitly as yes or no (got {fenced!r}) — refused, nothing stored"
            )
        for row in _list_site_findings(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"site finding {reference} is the same finding as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one finding) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "site_findings",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                discovery_date,
                kind,
                description,
                fenced,
                f"discovered {reference} {kind} {description} on {discovery_date}, fenced {fenced}",
            ),
        )


@archived_guard("site_finding", "record_site_finding_fact")
def _record_site_finding_fact(self: Store, finding_id: int, fact: str, fields: dict[str, Any]) -> None:
    date_col, ref_col, label = _FACTS[fact]
    with self.immediate():
        row = _get_site_finding(self, finding_id)
        if not row:
            raise ValueError("site finding not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(
                f"site finding {row['reference']} is {row['status']}; "
                f"a {label} cannot be recorded on it — nothing changed"
            )
        if row[date_col]:
            raise ValueError(
                f"site finding {row['reference']} already has {label} on "
                f"{row[date_col]}; withdraw it with a reason before "
                "recording another — nothing changed"
            )
        if fact == "instruction" and not row["notification_date"]:
            raise ValueError(
                f"site finding {row['reference']} has no PM notification "
                "recorded; record the notification before the PM "
                "instruction — refused, nothing changed"
            )
        fact_date = _date(fields, date_col)
        reference = _required(fields, ref_col) if ref_col else ""
        if fact_date < row["discovery_date"]:
            raise ValueError(
                f"{date_col} {fact_date} is before the discovery "
                f"date {row['discovery_date']} of finding {row['reference']} "
                "— refused, nothing changed"
            )
        if fact == "instruction" and fact_date < row["notification_date"]:
            raise ValueError(
                f"instruction_date {fact_date} is before the notification "
                f"date {row['notification_date']} of finding {row['reference']} "
                "— refused, nothing changed"
            )
        history = (row["history"] + f"\n{label} {fact_date}" + (f" by {reference}" if reference else "")).strip()
        if ref_col:
            self.conn.execute(
                f"UPDATE site_findings SET {date_col}=?, {ref_col}=?, history=? WHERE id=?",
                (fact_date, reference, history, finding_id),
            )
        else:
            self.conn.execute(
                f"UPDATE site_findings SET {date_col}=?, history=? WHERE id=?",
                (fact_date, history, finding_id),
            )
        self.conn.commit()


@archived_guard("site_finding", "withdraw_site_finding_fact")
def _withdraw_site_finding_fact(self: Store, finding_id: int, fact: str, reason: str) -> None:
    date_col, ref_col, label = _FACTS[fact]
    with self.immediate():
        row = _get_site_finding(self, finding_id)
        if not row:
            raise ValueError("site finding not found — nothing changed")
        reason = _reason(reason)
        if not row[date_col]:
            raise ValueError(
                f"site finding {row['reference']} has no {label}; there is nothing to withdraw — nothing changed"
            )
        was = row[date_col] + (f" by {row[ref_col]}" if ref_col and row[ref_col] else "")
        history = (row["history"] + f"\n{label} withdrawn (was {was}): {reason}").strip()
        if ref_col:
            self.conn.execute(
                f"UPDATE site_findings SET {date_col}=NULL, {ref_col}=NULL, history=? WHERE id=?",
                (history, finding_id),
            )
        else:
            self.conn.execute(
                f"UPDATE site_findings SET {date_col}=NULL, history=? WHERE id=?",
                (history, finding_id),
            )
        self.conn.commit()


@archived_guard("site_finding", "set_site_finding_status")
def _set_site_finding_status(self: Store, finding_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_site_finding(self, finding_id)
        if not row:
            raise ValueError("site finding not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"site finding {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        self.conn.execute(
            "UPDATE site_findings SET status=?, history=? WHERE id=?",
            (status, history, finding_id),
        )
        self.conn.commit()


def site_finding_standing(row: dict[str, Any], as_of: date | None) -> str:
    """Named standing of one finding at the chosen as-of date."""
    if row["status"] != "standing":
        return f"finding {row['status']} — not counted"
    if row["custody_date"]:
        return f"in Employer custody since {row['custody_date']} (GCC 19.1)"
    if not row["notification_date"]:
        if as_of is None:
            return "awaiting PM notification — choose an as_of date to count waiting days"
        discovered = date.fromisoformat(row["discovery_date"])
        if as_of < discovered:
            return f"awaiting PM notification — not yet discovered at {as_of.isoformat()}"
        days = (as_of - discovered).days
        return f"awaiting PM notification — {days} days since discovery at {as_of.isoformat()} (GCC 19.1)"
    if not row["instruction_date"]:
        return "awaiting PM instructions (GCC 19.1)"
    return "awaiting Employer custody (GCC 19.1)"


def _site_finding_totals(self: Store, contract_id: int) -> dict[str, int]:
    totals = {
        "standing": 0,
        "awaiting_notification": 0,
        "awaiting_instruction": 0,
        "awaiting_custody": 0,
        "in_custody": 0,
        "not_fenced": 0,
    }
    for row in _list_site_findings(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        if row["fenced"] != "yes":
            totals["not_fenced"] += 1
        if row["custody_date"]:
            totals["in_custody"] += 1
        elif not row["notification_date"]:
            totals["awaiting_notification"] += 1
        elif not row["instruction_date"]:
            totals["awaiting_instruction"] += 1
        else:
            totals["awaiting_custody"] += 1
    return totals
