"""Tree plantings register (SPD Appendix B(m)(vii)).

Progress reports include environmental mitigations and
issues: details of tree plantings and other mitigations
required undertaken in the reporting period (Appendix
B(m)(vii)).

Each entry is one mitigation undertaken in a reporting
period: the reference, reporting period, location and
details are recorded as typed.  Kind is explicit, never
defaulted: tree_planting carries the species and the number
planted (a whole count; zero is refused by name) as typed;
other_mitigation carries the mitigation required as typed
and is named other mitigation required against Appendix
B(m)(vii).  Correction and cancel/restore need a written
reason and history is preserved.
"""

from __future__ import annotations

import re
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import choice_field, reason_text, required_field, text_field
from .store_register import (
    insert_metric_entry,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
    update_metric_entry,
)

if TYPE_CHECKING:
    from .store import Store

_KINDS = ("tree_planting", "other_mitigation")
_WHOLE = re.compile(r"^[0-9]+$")


_required = required_field


_long = text_field


_reason = reason_text


_choice = partial(choice_field, style="tuple_or_assumed")


def _metric(fields: dict[str, Any]) -> dict[str, Any]:
    location = _required(fields, "location")
    details = _long(fields, "details")
    kind = _choice(fields, "kind", _KINDS)
    species = str(fields.get("species") or "").strip()
    planted_text = str(fields.get("trees_planted") or "").strip()
    mitigation = str(fields.get("mitigation_required") or "").strip()
    trees_planted = 0
    if kind == "tree_planting":
        species = _required(fields, "species")
        if not planted_text:
            raise ValueError("trees_planted is required — refused, nothing stored")
        if not _WHOLE.match(planted_text):
            raise ValueError(f"trees_planted {planted_text!r} is not a whole number — refused, nothing stored")
        trees_planted = int(planted_text)
        if trees_planted == 0:
            raise ValueError("trees_planted 0 names no planting; record the trees planted — refused, nothing stored")
        if mitigation:
            raise ValueError(
                "kind tree_planting carries no mitigation_required text; "
                "name it other_mitigation, or clear the text — refused, nothing stored"
            )
    else:
        mitigation = _long(fields, "mitigation_required")
        if species or planted_text:
            raise ValueError(
                "kind other_mitigation carries no species or trees_planted; "
                "name it tree_planting, or clear them — refused, nothing stored"
            )
    return {
        "location": location,
        "details": details,
        "kind": kind,
        "species": species,
        "trees_planted": trees_planted,
        "mitigation_required": mitigation,
    }


def tree_plantings_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['reporting_period']}: {row['details']} at {row['location']}"
    if row["kind"] == "tree_planting":
        return f"{head} — tree planting: {row['trees_planted']} {row['species']} planted (Appendix B(m)(vii))"
    return f"{head} — other mitigation required against Appendix B(m)(vii): {row['mitigation_required']}"


def _list_tree_plantings(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM tree_plantings WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_tree_plantings(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM tree_plantings WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_tree_plantings(self, entry_id), "tree plantings")


_COLUMNS = (
    "location",
    "details",
    "kind",
    "species",
    "trees_planted",
    "mitigation_required",
)


def _create_tree_plantings(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        metric = _metric(fields)
        refuse_duplicate_reference(_list_tree_plantings(self, contract_id), reference)
        history = (
            f"period {reporting_period}; location {metric['location']}; "
            f"kind {metric['kind']}; trees planted {metric['trees_planted']}"
        )
        return insert_metric_entry(
            self.conn, "tree_plantings", contract_id, reference, reporting_period, _COLUMNS, metric, history
        )


def _correct_tree_plantings(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        metric = _metric(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected location {row['location']}->{metric['location']}, "
            f"kind (was {row['kind']})->{metric['kind']}, "
            f"trees planted {row['trees_planted']}->{metric['trees_planted']}: {reason}"
        ).strip()
        update_metric_entry(self.conn, "tree_plantings", _COLUMNS, metric, history, entry_id)


def _set_tree_plantings_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "tree_plantings", _get_tree_plantings(self, entry_id), status, reason, "tree plantings"
        )


def _tree_plantings_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_tree_plantings(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "tree_planting": sum(1 for r in rows if r["kind"] == "tree_planting"),
        "other_mitigation": sum(1 for r in rows if r["kind"] == "other_mitigation"),
        "trees_planted": sum(int(r["trees_planted"]) for r in rows),
    }
