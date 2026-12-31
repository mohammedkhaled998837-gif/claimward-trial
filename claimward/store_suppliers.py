"""Suppliers register (SPD GCC 27.1-27.4).

The Contractor shall take measures to require its suppliers
(other than Subcontractors) not to employ or engage forced
labor including trafficked persons (GCC 27.1, as described in
9.4.14) or child labor (27.2, as described in 9.4.15), and to
adopt procedures and mitigation measures adequate to address
serious safety issues related to their personnel (27.3).
Natural resource materials shall be obtained only from
suppliers that can demonstrate, through applicable
verification and/or certification, that obtaining them is
not contributing to the risk of significant conversion or
significant degradation of natural or critical habitats
(27.4).  If a case or issue is identified, the Contractor
shall take measures to require the supplier to remedy it;
where the supplier does not remedy the situation (or cannot
continue to demonstrate for natural resources), the
Contractor shall within a reasonable period substitute the
supplier with one able to manage such risks / demonstrate.

Each entry records the supplier, the issue kind chosen
explicitly (never defaulted), when it was identified and
what was found.  Requiring remedy, the remedy itself and
substitution by a named substitute are recorded facts in
that order: substitution after a recorded remedy is refused
named, and a remedy requirement cannot be withdrawn while a
remedy or substitution stands on it.  "Reasonable period"
carries no number in the source, so none is invented: how
long an entry has been open is named only at a chosen as-of
date.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import get_entry, insert_entry, list_entries, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = {
    "forced_labor": "forced labor (GCC 27.1)",
    "child_labor": "child labor (GCC 27.2)",
    "serious_safety": "serious safety issue (GCC 27.3)",
    "natural_resource": "natural resource materials (GCC 27.4)",
}


_required = required_field


_choice = choice_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "kind",
    "supplier",
    "identified_date",
    "description",
)


def _list_suppliers(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "suppliers", contract_id, "identified_date")


def _get_supplier(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "suppliers", entry_id)


@archived_guard("contract", "create_supplier")
def _create_supplier(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = _choice(fields, "kind", KINDS)
        supplier = _required(fields, "supplier")
        identified = _date(fields, "identified_date")
        description = _required(fields, "description")
        for row in _list_suppliers(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "suppliers",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                supplier,
                identified,
                description,
                f"{kind} at {supplier} identified {identified}: {description}",
            ),
        )


@archived_guard("supplier", "require_supplier_remedy")
def _require_supplier_remedy(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_supplier(self, entry_id), "supplier")
        if row["remedy_required_date"]:
            raise ValueError(
                f"entry {row['reference']} already has remedy required on "
                f"{row['remedy_required_date']}; withdraw it with a reason "
                "before recording another — nothing changed"
            )
        required = _date(fields, "remedy_required_date")
        if required < row["identified_date"]:
            raise ValueError(
                f"remedy_required_date {required} is before the identified "
                f"date {row['identified_date']} of entry {row['reference']} "
                "— refused, nothing changed"
            )
        description = _required(fields, "description")
        history = (row["history"] + f"\nremedy required {required}: {description}").strip()
        update_entry(self.conn, "suppliers", ("remedy_required_date", "history"), (required, history), entry_id)


def _outcome_row(self: Store, entry_id: int, fact: str) -> dict[str, Any]:
    row = standing_entry(_get_supplier(self, entry_id), "supplier")
    if not row["remedy_required_date"]:
        raise ValueError(
            f"entry {row['reference']} has no remedy required recorded; "
            f"require the supplier to remedy before recording {fact} — "
            "refused, nothing changed"
        )
    return row


@archived_guard("supplier", "record_supplier_remedied")
def _record_supplier_remedied(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _outcome_row(self, entry_id, "the remedy")
        if row["remedied_date"]:
            raise ValueError(
                f"entry {row['reference']} already remedied on "
                f"{row['remedied_date']}; withdraw it with a reason before "
                "recording another — nothing changed"
            )
        if row["substituted_date"]:
            raise ValueError(
                f"entry {row['reference']} was substituted on "
                f"{row['substituted_date']}; a remedy after substitution "
                "is refused — nothing changed"
            )
        remedied = _date(fields, "remedied_date")
        if remedied < row["remedy_required_date"]:
            raise ValueError(
                f"remedied_date {remedied} is before remedy was required "
                f"on {row['remedy_required_date']} for entry "
                f"{row['reference']} — refused, nothing changed"
            )
        description = _required(fields, "description")
        days = (date.fromisoformat(remedied) - date.fromisoformat(row["remedy_required_date"])).days
        history = (row["history"] + f"\nremedied {remedied} ({days} days after remedy required): {description}").strip()
        update_entry(self.conn, "suppliers", ("remedied_date", "history"), (remedied, history), entry_id)


@archived_guard("supplier", "record_supplier_substitution")
def _record_supplier_substitution(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _outcome_row(self, entry_id, "substitution")
        if row["remedied_date"]:
            raise ValueError(
                f"entry {row['reference']} was remedied on "
                f"{row['remedied_date']}; substitution after a recorded "
                "remedy is refused — nothing changed"
            )
        if row["substituted_date"]:
            raise ValueError(
                f"entry {row['reference']} already substituted on "
                f"{row['substituted_date']}; withdraw it with a reason "
                "before recording another — nothing changed"
            )
        substituted = _date(fields, "substituted_date")
        if substituted < row["remedy_required_date"]:
            raise ValueError(
                f"substituted_date {substituted} is before remedy was "
                f"required on {row['remedy_required_date']} for entry "
                f"{row['reference']} — refused, nothing changed"
            )
        substitute = _required(fields, "substitute_supplier")
        description = _required(fields, "description")
        days = (date.fromisoformat(substituted) - date.fromisoformat(row["remedy_required_date"])).days
        history = (
            row["history"]
            + f"\nsubstituted {substituted} ({days} days after remedy required) by {substitute}: {description}"
        ).strip()
        update_entry(
            self.conn,
            "suppliers",
            ("substituted_date", "substitute_supplier", "history"),
            (substituted, substitute, history),
            entry_id,
        )


@archived_guard("supplier", "withdraw_supplier_fact")
def _withdraw_supplier_fact(self: Store, entry_id: int, fact: str, reason: str) -> None:
    with self.immediate():
        row = _get_supplier(self, entry_id)
        if not row:
            raise ValueError("supplier entry not found — nothing changed")
        reason = _reason(reason)
        if fact == "remedy":
            if not row["remedy_required_date"]:
                raise ValueError(
                    f"entry {row['reference']} has no remedy requirement; "
                    "there is nothing to withdraw — nothing changed"
                )
            if row["remedied_date"] or row["substituted_date"]:
                standing = "remedy" if row["remedied_date"] else "substitution"
                raise ValueError(
                    f"entry {row['reference']} has a {standing} recorded; "
                    f"withdraw the {standing} before the remedy "
                    "requirement — nothing changed"
                )
            history = (
                row["history"] + f"\nremedy requirement withdrawn (was {row['remedy_required_date']}): {reason}"
            ).strip()
            self.conn.execute(
                "UPDATE suppliers SET remedy_required_date=NULL, history=? WHERE id=?",
                (history, entry_id),
            )
        elif fact == "remedied":
            if not row["remedied_date"]:
                raise ValueError(
                    f"entry {row['reference']} has no remedy recorded; there is nothing to withdraw — nothing changed"
                )
            history = (row["history"] + f"\nremedy withdrawn (was {row['remedied_date']}): {reason}").strip()
            self.conn.execute(
                "UPDATE suppliers SET remedied_date=NULL, history=? WHERE id=?",
                (history, entry_id),
            )
        elif fact == "substitution":
            if not row["substituted_date"]:
                raise ValueError(
                    f"entry {row['reference']} has no substitution recorded; "
                    "there is nothing to withdraw — nothing changed"
                )
            history = (
                row["history"] + f"\nsubstitution withdrawn (was {row['substituted_date']} "
                f"by {row['substitute_supplier']}): {reason}"
            ).strip()
            self.conn.execute(
                "UPDATE suppliers SET substituted_date=NULL, substitute_supplier=NULL, history=? WHERE id=?",
                (history, entry_id),
            )
        else:  # pragma: no cover - routes only pass known facts
            raise ValueError(f"unknown fact {fact} — nothing changed")
        self.conn.commit()


@archived_guard("supplier", "correct_supplier")
def _correct_supplier(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_supplier(self, entry_id), "supplier")
        supplier = _required(fields, "supplier")
        description = _required(fields, "description")
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected supplier/description (was {row['supplier']}: {row['description']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE suppliers SET supplier=?, description=?, history=? WHERE id=?",
            (supplier, description, history, entry_id),
        )
        self.conn.commit()


@archived_guard("supplier", "set_supplier_status")
def _set_supplier_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "suppliers", _get_supplier(self, entry_id), status, reason, "supplier")


def supplier_standing(row: dict[str, Any], as_of: date | None) -> str:
    """Named standing of one entry at the chosen as-of date."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    identified = date.fromisoformat(row["identified_date"])
    if row["remedied_date"]:
        days = (date.fromisoformat(row["remedied_date"]) - date.fromisoformat(row["remedy_required_date"])).days
        return f"remedied {row['remedied_date']}, {days} days after remedy required (GCC 27)"
    if row["substituted_date"]:
        days = (date.fromisoformat(row["substituted_date"]) - date.fromisoformat(row["remedy_required_date"])).days
        return (
            f"substituted {row['substituted_date']} by {row['substitute_supplier']}, "
            f"{days} days after remedy required (GCC 27)"
        )
    if as_of is None:
        stage = "remedy required, awaiting remedy or substitution" if row["remedy_required_date"] else "open"
        return (
            f"{stage} — identified {row['identified_date']}; choose an "
            "as_of date to judge how long it has been open (GCC 27)"
        )
    open_days = (as_of - identified).days
    if row["remedy_required_date"]:
        since = (as_of - date.fromisoformat(row["remedy_required_date"])).days
        return (
            f"open {open_days} days since identified, {since} days since "
            f"remedy required, at {as_of.isoformat()} — awaiting remedy "
            "or substitution within a reasonable period (GCC 27)"
        )
    return (
        f"open {open_days} days since identified at {as_of.isoformat()} "
        "— remedy not yet required of the supplier (GCC 27)"
    )


def _supplier_totals(self: Store, contract_id: int, as_of: str | None = None) -> dict[str, int]:
    totals = {
        "standing": 0,
        "forced_labor": 0,
        "child_labor": 0,
        "serious_safety": 0,
        "natural_resource": 0,
        "remedy_required": 0,
        "remedied": 0,
        "substituted": 0,
        "open": 0,
        "awaiting_substitution": 0,
        "awaiting_remedy_requirement": 0,
    }
    for row in _list_suppliers(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        totals[row["kind"]] += 1
        if row["remedy_required_date"]:
            totals["remedy_required"] += 1
        if row["remedied_date"]:
            totals["remedied"] += 1
        elif row["substituted_date"]:
            totals["substituted"] += 1
        else:
            totals["open"] += 1
            if row["remedy_required_date"]:
                totals["awaiting_substitution"] += 1
            else:
                totals["awaiting_remedy_requirement"] += 1
    return totals
