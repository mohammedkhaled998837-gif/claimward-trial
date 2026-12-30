"""Site property register (SPD GCC 63.1).

All Materials on the Site, Plant, Equipment, Temporary Works,
and Works shall be deemed to be the property of the Employer if
the Contract is terminated because of the Contractor's default
(GCC 63.1).

Each entry names the item, its kind chosen explicitly from the
five GCC 63.1 categories, a Decimal quantity with a named unit,
and its place on Site.  The termination outcome is chosen
explicitly -- no termination yet, terminated because of the
Contractor's default, or terminated for another reason -- with a
termination reference required when terminated and refused when
not.  Only the contractor-default outcome deems the item the
Employer's property; another termination is named as not deemed
by GCC 63.1 and no other ownership is invented.  Correction and
cancel/restore need a written reason and history is preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_fields import reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

PROPERTY_KINDS = {
    "materials": "Materials on the Site — خامات في الموقع",
    "plant": "Plant — معدات رئيسية",
    "equipment": "Equipment — معدات",
    "temporary_works": "Temporary Works — أعمال مؤقتة",
    "works": "Works — الأعمال",
}

OUTCOMES = {
    "no_termination": "no termination yet — لسه مفيش إنهاء",
    "contractor_default": ("terminated because of the Contractor's default — إنهاء بسبب إخلال المقاول"),
    "other_termination": "terminated for another reason — إنهاء لسبب تاني",
}


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "item",
    "kind",
    "quantity",
    "unit",
    "place",
    "outcome",
    "termination_reference",
)


def _outcome(fields: dict[str, Any]) -> tuple[str, str]:
    outcome = str(fields.get("outcome") or "").strip()
    if outcome not in OUTCOMES:
        raise ValueError(
            f"outcome must be chosen explicitly as one of "
            f"{sorted(OUTCOMES)} (got {outcome!r}); whether the "
            "Contract was terminated, and why, is never guessed "
            "— refused, nothing stored"
        )
    reference = str(fields.get("termination_reference") or "").strip()
    if outcome == "no_termination" and reference:
        raise ValueError(
            f"termination_reference {reference} named but no "
            "termination is recorded; GCC 63.1 deems property the "
            "Employer's only on a contractor-default termination "
            "— refused, nothing stored"
        )
    if outcome != "no_termination" and not reference:
        raise ValueError(
            "termination_reference is required: a terminated "
            "outcome must name its termination — refused, "
            "nothing stored"
        )
    too_long = name_too_long("termination_reference", reference) if reference else None
    if too_long:
        raise ValueError(too_long)
    return outcome, reference


def property_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    label = f"{row['item']} ({PROPERTY_KINDS[row['kind']]})"
    if row["outcome"] == "contractor_default":
        return (
            f"{label} deemed to be the property of the Employer — GCC 63.1, termination {row['termination_reference']}"
        )
    if row["outcome"] == "other_termination":
        return (
            f"{label}: GCC 63.1 does not deem it the Employer's "
            f"property (termination {row['termination_reference']} "
            "was not because of the Contractor's default); no "
            "other ownership is invented"
        )
    return (
        f"{label}: no termination recorded yet; GCC 63.1 deeming "
        "is conditional on a contractor-default termination — "
        "awaiting, nothing deemed yet"
    )


def _list_site_property(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM site_property WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_site_property(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM site_property WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_site_property(self, entry_id), "site property")


def _create_site_property(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        item = _required(fields, "item")
        kind = str(fields.get("kind") or "").strip()
        if kind not in PROPERTY_KINDS:
            raise ValueError(
                f"kind must be chosen explicitly as one of "
                f"{sorted(PROPERTY_KINDS)} (got {kind!r}); the "
                "GCC 63.1 category is never guessed — refused, "
                "nothing stored"
            )
        quantity = parse_decimal(fields.get("quantity"), "quantity")
        if quantity <= 0:
            raise ValueError(f"quantity {quantity} must be more than zero — refused, nothing stored")
        unit = _required(fields, "unit")
        place = _required(fields, "place")
        outcome, termination_reference = _outcome(fields)
        for row in _list_site_property(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "site_property",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                item,
                kind,
                format(quantity, "f"),
                unit,
                place,
                outcome,
                termination_reference,
                f"{item} ({kind}) {format(quantity, 'f')} {unit} at {place}, {outcome}",
            ),
        )


def _correct_site_property(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        outcome, termination_reference = _outcome(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected outcome (was {row['outcome']} {row['termination_reference']!r}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "site_property",
            ("outcome", "termination_reference", "history"),
            (outcome, termination_reference, history),
            entry_id,
        )


def _set_site_property_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "site_property", _get_site_property(self, entry_id), status, reason, "site property"
        )


def _site_property_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_site_property(self, contract_id) if r["status"] == "standing"]
    totals: dict[str, Any] = {
        "standing": len(rows),
        "deemed_employer": sum(1 for r in rows if r["outcome"] == "contractor_default"),
        "other_termination": sum(1 for r in rows if r["outcome"] == "other_termination"),
        "awaiting": sum(1 for r in rows if r["outcome"] == "no_termination"),
    }
    for kind in PROPERTY_KINDS:
        totals[kind] = sum(1 for r in rows if r["kind"] == kind)
    return totals
