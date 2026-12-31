"""Loss/damage repair register (SPD GCC 56.1).

Loss or damage to the Works or Materials to be incorporated
in the Works between the Start Date and the end of the
Defects Correction periods is remedied by the Contractor at
the Contractor's cost if it arises from the Contractor's
acts or omissions.  The register records each loss/damage
exactly as it happened — subject (Works or Materials) and
cause (the Contractor's acts/omissions, or another cause
named in writing) chosen explicitly, never defaulted — and,
once remedied, the remedy date, what was done and its cost
in a named currency.  Remedied cost is totalled by cause and
currency separately: another cause is never counted as the
Contractor's cost and currencies are never mixed or
converted.  A standing entry with no remedy yet is named
unremedied.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

SUBJECTS = ("works", "materials")
CAUSES = ("contractor", "other")


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "subject",
    "description",
    "occurrence_date",
    "cause",
    "cause_detail",
    "currency",
)


def _list_repairs(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM repairs WHERE contract_id=? ORDER BY occurrence_date, id",
            (contract_id,),
        )
    ]


def _get_repair(self: Store, repair_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM repairs WHERE id=?", (repair_id,)).fetchone()
    return dict(row) if row else None


@archived_guard("contract", "create_repair")
def _create_repair(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        subject = str(fields.get("subject") or "").strip()
        if subject not in SUBJECTS:
            raise ValueError(
                f"subject must be chosen explicitly as works or materials (got {subject!r}) — refused, nothing stored"
            )
        description = _required(fields, "description")
        raw_date = str(fields.get("occurrence_date") or "").strip()
        if not raw_date:
            raise ValueError("occurrence_date is required — refused, nothing stored")
        occurrence_date = parse_date(raw_date, "occurrence_date")
        cause = str(fields.get("cause") or "").strip()
        if cause not in CAUSES:
            raise ValueError(
                "cause must be chosen explicitly as contractor (the "
                "Contractor's acts or omissions, GCC 56.1) or other "
                f"(got {cause!r}) — refused, nothing stored"
            )
        cause_detail = str(fields.get("cause_detail") or "").strip()
        if cause == "other" and not cause_detail:
            raise ValueError(
                "cause_detail is required when the cause is other — name the cause in writing; refused, nothing stored"
            )
        too_long = name_too_long("cause_detail", cause_detail)
        if too_long:
            raise ValueError(too_long)
        currency = _required(fields, "currency")
        for row in _list_repairs(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"repair {reference} is the same loss/damage as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "repairs",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                subject,
                description,
                occurrence_date,
                cause,
                cause_detail,
                currency,
                f"{subject} loss/damage {reference} on {occurrence_date}, cause {cause}",
            ),
        )


@archived_guard("repair", "record_repair_remedy")
def _record_repair_remedy(self: Store, repair_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_repair(self, repair_id)
        if not row:
            raise ValueError("repair not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(
                f"repair {row['reference']} is {row['status']}; a remedy cannot be recorded on it — nothing changed"
            )
        if row["remedy_date"]:
            raise ValueError(
                f"repair {row['reference']} was already remedied on "
                f"{row['remedy_date']} at cost {row['repair_cost']} "
                f"{row['currency']}; withdraw that remedy with a reason "
                "before recording another — nothing changed"
            )
        raw_date = str(fields.get("remedy_date") or "").strip()
        if not raw_date:
            raise ValueError("remedy_date is required — refused, nothing changed")
        remedy_date = parse_date(raw_date, "remedy_date")
        if remedy_date < row["occurrence_date"]:
            raise ValueError(
                f"remedy_date {remedy_date} is before the occurrence "
                f"date {row['occurrence_date']} of repair "
                f"{row['reference']} — refused, nothing changed"
            )
        raw_cost = str(fields.get("repair_cost") or "").strip()
        if not raw_cost:
            raise ValueError(
                "repair_cost is required — write the cost explicitly "
                "(write 0 if the remedy cost nothing); refused, nothing changed"
            )
        repair_cost = parse_decimal(raw_cost, "repair_cost")
        if repair_cost < 0:
            raise ValueError(f"repair_cost {repair_cost} is negative — refused, nothing changed")
        remedy_description = _required(fields, "remedy_description")
        history = (
            row["history"] + f"\nremedied {remedy_date} cost {repair_cost} {row['currency']}: {remedy_description}"
        ).strip()
        update_entry(
            self.conn,
            "repairs",
            ("remedy_date", "repair_cost", "remedy_description", "history"),
            (remedy_date, str(repair_cost), remedy_description, history),
            repair_id,
        )


@archived_guard("repair", "withdraw_repair_remedy")
def _withdraw_repair_remedy(self: Store, repair_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_repair(self, repair_id)
        if not row:
            raise ValueError("repair not found — nothing changed")
        reason = _reason(reason)
        if not row["remedy_date"]:
            raise ValueError(
                f"repair {row['reference']} has no remedy recorded; there is nothing to withdraw — nothing changed"
            )
        history = (
            row["history"] + f"\nremedy withdrawn (was {row['remedy_date']} cost "
            f"{row['repair_cost']} {row['currency']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE repairs SET remedy_date=NULL, repair_cost=NULL, remedy_description='', history=? WHERE id=?",
            (history, repair_id),
        )
        self.conn.commit()


@archived_guard("repair", "set_repair_status")
def _set_repair_status(self: Store, repair_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_repair(self, repair_id)
        if not row:
            raise ValueError("repair not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"repair {row['reference']} is {row['status']}; it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "repairs", ("status", "history"), (status, history), repair_id)


def repair_standing(row: dict[str, Any]) -> str:
    """Named standing of one repair row."""
    if row["status"] != "standing":
        return f"repair {row['status']}"
    if not row["remedy_date"]:
        if row["cause"] == "contractor":
            return "unremedied — to be remedied at the Contractor's cost (GCC 56.1)"
        return "unremedied — other named cause, not the Contractor's cost (GCC 56.1)"
    if row["cause"] == "contractor":
        return "remedied at the Contractor's cost (GCC 56.1)"
    return "remedied — other named cause, not the Contractor's cost (GCC 56.1)"


def _repair_totals(self: Store, contract_id: int) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "unremedied": 0,
        "contractor_unremedied": 0,
        "remedied_cost": {},
    }
    for row in _list_repairs(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        if not row["remedy_date"]:
            totals["unremedied"] += 1
            if row["cause"] == "contractor":
                totals["contractor_unremedied"] += 1
        else:
            key = (row["cause"], row["currency"])
            totals["remedied_cost"][key] = totals["remedied_cost"].get(key, Decimal("0")) + Decimal(row["repair_cost"])
    return totals
