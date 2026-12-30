"""Waste management register (Appendix B(m)(vi)).

Progress reports give, under environmental mitigations and
issues, waste management: types and quantities generated
and managed, including amount taken offsite (and by whom)
or reused/recycled/disposed on-site (Appendix B(m)(vi)).

Each entry is one waste type in a reporting period: the
reference, reporting period, waste type and quantity
generated and managed as typed (no unit or conversion
invented) are recorded as typed and nothing is invented.
The route is chosen explicitly, never defaulted:
taken_offsite carries the amount taken offsite and by whom
as typed; reused_on_site, recycled_on_site and
disposed_on_site carry the on-site handling as typed and
are named against Appendix B(m)(vi).  Cross-state fields
are refused.  Correction of the waste type, quantity,
route and route fields and cancel/restore need a written
reason and history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import reason_text, required_field, text_field
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

_ROUTES = ("taken_offsite", "reused_on_site", "recycled_on_site", "disposed_on_site")


_required = required_field


_text = text_field


_optional = partial(text_field, required=False)


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "reporting_period",
    "waste_type",
    "quantity_generated_managed",
    "route",
    "amount_taken_offsite",
    "taken_offsite_by",
    "onsite_handling",
)


def _waste(fields: dict[str, Any]) -> tuple[str, str, str, str, str, str]:
    waste_type = _required(fields, "waste_type")
    quantity = _required(fields, "quantity_generated_managed")
    route = str(fields.get("route") or "").strip()
    if route not in _ROUTES:
        raise ValueError(
            "route must be chosen explicitly as taken_offsite, "
            "reused_on_site, recycled_on_site or disposed_on_site "
            f"(got {route!r}); amount taken offsite (and by whom) "
            "or reused/recycled/disposed on-site "
            "(Appendix B(m)(vi)) — refused, nothing stored"
        )
    amount_offsite = _optional(fields, "amount_taken_offsite")
    offsite_by = _optional(fields, "taken_offsite_by")
    onsite = _optional(fields, "onsite_handling")
    if route == "taken_offsite":
        if not amount_offsite or not offsite_by:
            raise ValueError(
                "amount_taken_offsite and taken_offsite_by are "
                "required when waste is taken offsite "
                "(Appendix B(m)(vi)) — refused, nothing stored"
            )
        if onsite:
            raise ValueError(
                "onsite_handling must be empty when waste is taken "
                "offsite (Appendix B(m)(vi)) — refused, nothing stored"
            )
    else:
        if amount_offsite or offsite_by:
            raise ValueError(
                "amount_taken_offsite and taken_offsite_by must be "
                f"empty when waste is {route} (Appendix B(m)(vi)) "
                "— refused, nothing stored"
            )
        if not onsite:
            raise ValueError(
                f"onsite_handling is required when waste is {route} (Appendix B(m)(vi)) — refused, nothing stored"
            )
    return waste_type, quantity, route, amount_offsite, offsite_by, onsite


def waste_management_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['reporting_period']}"
    base = (
        f"{head} — waste management: {row['waste_type']}, {row['quantity_generated_managed']} generated and managed; "
    )
    if row["route"] == "taken_offsite":
        return base + f"taken offsite {row['amount_taken_offsite']} by {row['taken_offsite_by']} (Appendix B(m)(vi))"
    return base + f"{row['route']}: {row['onsite_handling']} (Appendix B(m)(vi))"


def _list_waste_management(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM waste_management WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_waste_management(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM waste_management WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_waste_management(self, entry_id), "waste management")


def _create_waste_management(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        waste_type, quantity, route, amount_offsite, offsite_by, onsite = _waste(fields)
        refuse_duplicate_reference(_list_waste_management(self, contract_id), reference)
        history = f"period {reporting_period}; route {route}"
        return insert_entry(
            self.conn,
            "waste_management",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                reporting_period,
                waste_type,
                quantity,
                route,
                amount_offsite,
                offsite_by,
                onsite,
                history,
            ),
        )


def _correct_waste_management(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        waste_type, quantity, route, amount_offsite, offsite_by, onsite = _waste(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected waste (was route {row['route']}): {reason}").strip()
        update_entry(
            self.conn,
            "waste_management",
            (
                "waste_type",
                "quantity_generated_managed",
                "route",
                "amount_taken_offsite",
                "taken_offsite_by",
                "onsite_handling",
                "history",
            ),
            (waste_type, quantity, route, amount_offsite, offsite_by, onsite, history),
            entry_id,
        )


def _set_waste_management_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "waste_management", _get_waste_management(self, entry_id), status, reason, "waste management"
        )


def _waste_management_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_waste_management(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "taken_offsite": sum(1 for r in rows if r["route"] == "taken_offsite"),
        "reused_on_site": sum(1 for r in rows if r["route"] == "reused_on_site"),
        "recycled_on_site": sum(1 for r in rows if r["route"] == "recycled_on_site"),
        "disposed_on_site": sum(1 for r in rows if r["route"] == "disposed_on_site"),
    }
