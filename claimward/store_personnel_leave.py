"""Personnel leave register (SPD GCC 9.4.7).

The Contractor shall, in all dealings with the Contractor's
Personnel, pay due regard to all recognized festivals, official
holidays, religious or other customs and all local laws and
regulations pertaining to the employment of labor.  The
Contractor shall provide the Contractor's Personnel annual
holiday and sick, maternity and family leave, as required by
applicable laws or as stated in the Specification (GCC 9.4.7).

Each entry is one person's leave entitlement for a period: the
leave type and its basis (applicable law or Specification) are
chosen explicitly with no default, the basis reference and the
festivals/holidays/customs regarded are recorded as typed (no
law is invented), and entitlement/taken days are Decimal.
Taken above entitlement is refused naming GCC 9.4.7; remaining
is derived and exhausted is named.  A second standing entry for
the same person and leave type with an overlapping period is
refused so leave is never counted twice.  Correction of taken
days and cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import choice_field, date_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import insert_entry, refuse_duplicate_reference, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

LEAVE_TYPES = {
    "annual": "Annual holiday — إجازة سنوية",
    "sick": "Sick leave — إجازة مرضية",
    "maternity": "Maternity leave — إجازة وضع",
    "family": "Family leave — إجازة عائلية",
}

LEAVE_BASES = {
    "applicable_law": "Required by applicable law — مطلوبة بالقانون المعمول به",
    "specification": "Stated in the Specification — منصوص عليها في المواصفات",
}


_required = required_field


_reason = reason_text


_choice = partial(choice_field, style="dict_never_guessed")


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "person_name",
    "leave_type",
    "basis",
    "basis_reference",
    "festival_custom",
    "period_start",
    "period_end",
    "entitlement_days",
    "taken_days",
)


def _days(fields: dict[str, Any], name: str) -> Decimal:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required — refused, nothing stored")
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"{name} {raw!r} is not a number of days — refused, nothing stored") from None
    if not value.is_finite():
        raise ValueError(f"{name} {raw!r} is not a finite number of days — refused, nothing stored")
    return value


def _fmt(value: Decimal) -> str:
    return format(value.normalize(), "f")


def personnel_leave_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry; remaining derived, exhausted named."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    entitlement = Decimal(row["entitlement_days"])
    taken = Decimal(row["taken_days"])
    remaining = entitlement - taken
    state = "exhausted — خلصت" if remaining == 0 else f"remaining {_fmt(remaining)} days"
    return (
        f"{row['reference']} {row['person_name']}: {row['leave_type']} leave "
        f"({row['basis']}, {row['basis_reference']}), entitlement "
        f"{_fmt(entitlement)} days, taken {_fmt(taken)}, {state} "
        f"(GCC 9.4.7)"
    )


def _list_personnel_leave(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM personnel_leave WHERE contract_id=? ORDER BY period_start, reference, id",
            (contract_id,),
        )
    ]


def _get_personnel_leave(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM personnel_leave WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_personnel_leave(self, entry_id), "personnel leave")


def _overlap_refusal(
    self: Store,
    contract_id: int,
    person_name: str,
    leave_type: str,
    start: str,
    end: str,
    exclude_id: int | None = None,
) -> None:
    for row in _list_personnel_leave(self, contract_id):
        if row["id"] == exclude_id or row["status"] != "standing":
            continue
        if (
            identity_key(row["person_name"]) == identity_key(person_name)
            and row["leave_type"] == leave_type
            and row["period_start"] <= end
            and start <= row["period_end"]
        ):
            raise ValueError(
                f"{person_name} already has standing {leave_type} leave "
                f"{row['reference']} for {row['period_start']} to "
                f"{row['period_end']} overlapping {start} to {end}; "
                "leave is never counted twice — correct that entry "
                "instead, nothing stored"
            )


def _create_personnel_leave(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        person_name = _required(fields, "person_name")
        leave_type = _choice(fields, "leave_type", LEAVE_TYPES)
        basis = _choice(fields, "basis", LEAVE_BASES)
        basis_reference = _required(fields, "basis_reference")
        festival_custom = _required(fields, "festival_custom")
        start = _date(fields, "period_start")
        end = _date(fields, "period_end")
        if date.fromisoformat(end) < date.fromisoformat(start):
            raise ValueError(f"period_end {end} is before period_start {start} — refused, nothing stored")
        entitlement = _days(fields, "entitlement_days")
        taken = _days(fields, "taken_days")
        if entitlement <= 0:
            raise ValueError(
                f"entitlement_days {_fmt(entitlement)} is not positive; "
                "GCC 9.4.7 leave provided is a positive entitlement — "
                "refused, nothing stored"
            )
        if taken < 0 or taken > entitlement:
            raise ValueError(
                f"taken_days {_fmt(taken)} is outside 0 to entitlement "
                f"{_fmt(entitlement)} (GCC 9.4.7) — refused, nothing stored"
            )
        refuse_duplicate_reference(_list_personnel_leave(self, contract_id), reference)
        _overlap_refusal(self, contract_id, person_name, leave_type, start, end)
        history = (
            f"{person_name} {leave_type} leave ({basis}: {basis_reference}) "
            f"{start} to {end}; entitlement {_fmt(entitlement)} days, "
            f"taken {_fmt(taken)}"
        )
        return insert_entry(
            self.conn,
            "personnel_leave",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                person_name,
                leave_type,
                basis,
                basis_reference,
                festival_custom,
                start,
                end,
                _fmt(entitlement),
                _fmt(taken),
                history,
            ),
        )


def _correct_personnel_leave(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        taken = _days(fields, "taken_days")
        entitlement = Decimal(row["entitlement_days"])
        if taken < 0 or taken > entitlement:
            raise ValueError(
                f"taken_days {_fmt(taken)} is outside 0 to entitlement "
                f"{_fmt(entitlement)} (GCC 9.4.7) — refused, nothing changed"
            )
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"]
            + f"\ncorrected taken days (was taken {_fmt(Decimal(row['taken_days']))}, "
            + f"now taken {_fmt(taken)}): {reason}"
        ).strip()
        update_entry(self.conn, "personnel_leave", ("taken_days", "history"), (_fmt(taken), history), entry_id)


def _set_personnel_leave_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_personnel_leave(self, entry_id)
        if not row:
            raise ValueError("personnel leave entry not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"entry {row['reference']} is {row['status']}; it cannot move to {status} from there — nothing changed"
            )
        if status == "standing":
            _overlap_refusal(
                self,
                row["contract_id"],
                row["person_name"],
                row["leave_type"],
                row["period_start"],
                row["period_end"],
                exclude_id=entry_id,
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "personnel_leave", ("status", "history"), (status, history), entry_id)


def _personnel_leave_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_personnel_leave(self, contract_id) if r["status"] == "standing"]
    entitlement = sum((Decimal(r["entitlement_days"]) for r in rows), Decimal(0))
    taken = sum((Decimal(r["taken_days"]) for r in rows), Decimal(0))
    totals: dict[str, Any] = {
        "standing": len(rows),
        "entitlement_days": _fmt(entitlement),
        "taken_days": _fmt(taken),
        "remaining_days": _fmt(entitlement - taken),
        "exhausted": sum(1 for r in rows if Decimal(r["taken_days"]) == Decimal(r["entitlement_days"])),
    }
    for leave_type in LEAVE_TYPES:
        totals[leave_type] = sum(1 for r in rows if r["leave_type"] == leave_type)
    return totals
