"""Spill clean-ups register (Appendix B(m)(v)).

Progress reports give, under environmental mitigations and
issues, spill clean-ups, if any: material spilled,
location, amount, actions taken, material disposal (report
all spills that result in water or soil contamination)
(Appendix B(m)(v)).

Each entry is one spill clean-up: the reference, reporting
period, material spilled, location, amount as typed (no
unit or conversion invented), actions taken and material
disposal are recorded as typed and nothing is invented.
Contamination is chosen explicitly, never defaulted:
water, soil, water_and_soil, or no_contamination named
against Appendix B(m)(v).  Correction of the material,
location, amount, actions, disposal and contamination
fields and cancel/restore need a written reason and
history is preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_fields import reason_text, required_field, text_field
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

_CONTAMINATIONS = ("water", "soil", "water_and_soil", "no_contamination")


_required = required_field


_text = text_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "reporting_period",
    "material_spilled",
    "location",
    "amount",
    "actions_taken",
    "material_disposal",
    "contamination",
)


def _spill(fields: dict[str, Any]) -> tuple[str, str, str, str, str, str]:
    material_spilled = _required(fields, "material_spilled")
    location = _required(fields, "location")
    amount = _required(fields, "amount")
    actions_taken = _text(fields, "actions_taken")
    material_disposal = _text(fields, "material_disposal")
    contamination = str(fields.get("contamination") or "").strip()
    if contamination not in _CONTAMINATIONS:
        raise ValueError(
            f"contamination must be chosen explicitly as water, "
            f"soil, water_and_soil or no_contamination "
            f"(got {contamination!r}); report all spills that "
            "result in water or soil contamination "
            "(Appendix B(m)(v)) — refused, nothing stored"
        )
    return (
        material_spilled,
        location,
        amount,
        actions_taken,
        material_disposal,
        contamination,
    )


def spill_cleanups_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['reporting_period']}"
    if row["contamination"] == "no_contamination":
        return (
            f"{head} — spill clean-up: {row['material_spilled']} "
            f"at {row['location']}, amount {row['amount']}; "
            f"actions taken: {row['actions_taken']}; material "
            f"disposal: {row['material_disposal']}; no water or "
            "soil contamination (Appendix B(m)(v))"
        )
    return (
        f"{head} — spill clean-up: {row['material_spilled']} "
        f"at {row['location']}, amount {row['amount']}; "
        f"actions taken: {row['actions_taken']}; material "
        f"disposal: {row['material_disposal']}; contamination: "
        f"{row['contamination']} (Appendix B(m)(v))"
    )


def _list_spill_cleanups(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM spill_cleanups WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_spill_cleanups(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM spill_cleanups WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_spill_cleanups(self, entry_id), "spill clean-up")


def _create_spill_cleanups(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        material, location, amount, actions, disposal, contamination = _spill(fields)
        refuse_duplicate_reference(_list_spill_cleanups(self, contract_id), reference)
        history = f"period {reporting_period}; contamination {contamination}"
        return insert_entry(
            self.conn,
            "spill_cleanups",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                reporting_period,
                material,
                location,
                amount,
                actions,
                disposal,
                contamination,
                history,
            ),
        )


def _correct_spill_cleanups(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        material, location, amount, actions, disposal, contamination = _spill(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected spill (was contamination {row['contamination']}): {reason}").strip()
        update_entry(
            self.conn,
            "spill_cleanups",
            (
                "material_spilled",
                "location",
                "amount",
                "actions_taken",
                "material_disposal",
                "contamination",
                "history",
            ),
            (material, location, amount, actions, disposal, contamination, history),
            entry_id,
        )


def _set_spill_cleanups_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "spill_cleanups", _get_spill_cleanups(self, entry_id), status, reason, "spill clean-up"
        )


def _spill_cleanups_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_spill_cleanups(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "water": sum(1 for r in rows if r["contamination"] == "water"),
        "soil": sum(1 for r in rows if r["contamination"] == "soil"),
        "water_and_soil": sum(1 for r in rows if r["contamination"] == "water_and_soil"),
        "no_contamination": sum(1 for r in rows if r["contamination"] == "no_contamination"),
    }
