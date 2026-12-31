"""Signage register (SPD GCC 15.3).

The Contractor shall not post, and shall ensure that its
Subcontractors/suppliers/manufacturers and Contractor's
Personnel shall not post, any signage on the Site, or in
any other place where the Works will be carried out, except
such signage as is required under the Contract, including
by the Laws of the Country, or has been approved by the
Employer; signage includes flags, billboards, advertising
materials and any other similar item separately posted on
the Site (GCC 15.3).

Each entry records one posted sign: who posted it, what
kind of signage it is, where it stands, and on what basis
-- required under the Contract, required by the Laws of
the Country, approved by the Employer, or no basis at all
-- every choice made explicitly, never defaulted.  A
claimed basis must name its source; a sign with no basis
standing is named prohibited, with its age judged only at
a chosen as-of date -- the source sets no removal deadline,
so none is invented.  Employer approval obtained later and
removal are recorded as facts, each withdrawable with a
written reason.
"""

from __future__ import annotations

from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, reason_text, required_field, text_field
from .store_identity import identity_key
from .store_register import (
    get_entry,
    insert_entry,
    list_entries,
    set_entry_status,
    standing_entry,
    update_entry,
)

if TYPE_CHECKING:
    from .store import Store

POSTER_KINDS = {
    "contractor": "contractor",
    "subcontractor": "subcontractor",
    "supplier": "supplier",
    "manufacturer": "manufacturer",
    "personnel": "contractor's personnel",
}

SIGNAGE_KINDS = {
    "flag": "flag",
    "billboard": "billboard",
    "advertising": "advertising material",
    "other": "other similar item",
}

LOCATION_KINDS = {
    "site": "on the Site",
    "other_works_place": "other place where the Works are carried out",
}

BASES = {
    "required_contract": "required under the Contract",
    "required_law": "required by the Laws of the Country",
    "employer_approved": "approved by the Employer",
    "no_basis": "no basis",
}


_required = required_field


_optional = partial(text_field, required=False, length="name")


_choice = choice_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "poster_kind",
    "poster_name",
    "signage_kind",
    "other_kind_name",
    "location_kind",
    "location",
    "basis",
    "basis_reference",
    "posted_date",
    "description",
)


def _list_signage(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "signage", contract_id, "posted_date")


def _get_signage(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "signage", entry_id)


@archived_guard("contract", "create_signage")
def _create_signage(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        poster_kind = _choice(fields, "poster_kind", POSTER_KINDS)
        poster_name = _required(fields, "poster_name")
        signage_kind = _choice(fields, "signage_kind", SIGNAGE_KINDS)
        other_kind_name = _optional(fields, "other_kind_name")
        if signage_kind == "other" and not other_kind_name:
            raise ValueError(
                "other_kind_name is required when signage_kind is other; "
                "name the similar item — refused, nothing stored"
            )
        if signage_kind != "other" and other_kind_name:
            raise ValueError(
                f"other_kind_name {other_kind_name!r} belongs only to an "
                f"other signage kind, not {signage_kind} — refused, nothing stored"
            )
        location_kind = _choice(fields, "location_kind", LOCATION_KINDS)
        location = _required(fields, "location")
        basis = _choice(fields, "basis", BASES)
        basis_reference = _optional(fields, "basis_reference")
        if basis != "no_basis" and not basis_reference:
            raise ValueError(
                "basis_reference is required when a basis is claimed; "
                "name the requirement or approval — refused, nothing stored"
            )
        if basis == "no_basis" and basis_reference:
            raise ValueError(
                f"basis_reference {basis_reference!r} cannot stand with "
                "basis no_basis; choose the basis it names — refused, nothing stored"
            )
        posted = _date(fields, "posted_date")
        description = _required(fields, "description")
        for row in _list_signage(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "signage",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                poster_kind,
                poster_name,
                signage_kind,
                other_kind_name or None,
                location_kind,
                location,
                basis,
                basis_reference or None,
                posted,
                description,
                f"{signage_kind} posted by {poster_name} ({poster_kind}) at "
                f"{location} on {posted}, basis {basis}"
                + (f" ({basis_reference})" if basis_reference else "")
                + f": {description}",
            ),
        )


@archived_guard("signage", "approve_signage")
def _approve_signage(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_signage(self, entry_id), "signage")
        if row["removed_date"]:
            raise ValueError(
                f"entry {row['reference']} was removed on {row['removed_date']}; "
                "withdraw the removal with a reason before recording an "
                "approval — nothing changed"
            )
        if row["basis"] != "no_basis":
            raise ValueError(
                f"entry {row['reference']} already stands on basis "
                f"{row['basis']} ({row['basis_reference']}); an employer "
                "approval belongs only to a sign with no basis — "
                "nothing changed"
            )
        approval_date = _date(fields, "approval_date")
        if approval_date < row["posted_date"]:
            raise ValueError(
                f"approval_date {approval_date} is before the posted date "
                f"{row['posted_date']} of entry {row['reference']} — "
                "refused, nothing changed"
            )
        approval_reference = _required(fields, "approval_reference")
        history = (
            row["history"] + f"\napproved by the Employer {approval_date} ({approval_reference}) (GCC 15.3)"
        ).strip()
        self.conn.execute(
            "UPDATE signage SET basis='employer_approved', basis_reference=?, history=? WHERE id=?",
            (approval_reference, history, entry_id),
        )
        self.conn.commit()


@archived_guard("signage", "withdraw_signage_approval")
def _withdraw_signage_approval(self: Store, entry_id: int, reason: str) -> None:
    with self.immediate():
        row = standing_entry(_get_signage(self, entry_id), "signage")
        reason = _reason(reason)
        if row["basis"] != "employer_approved":
            raise ValueError(
                f"entry {row['reference']} stands on basis {row['basis']}; "
                "there is no employer approval to withdraw — nothing changed"
            )
        history = (row["history"] + f"\nemployer approval withdrawn (was {row['basis_reference']}): {reason}").strip()
        self.conn.execute(
            "UPDATE signage SET basis='no_basis', basis_reference=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("signage", "remove_signage")
def _remove_signage(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_signage(self, entry_id), "signage")
        if row["removed_date"]:
            raise ValueError(
                f"entry {row['reference']} is already removed on "
                f"{row['removed_date']}; withdraw it with a reason before "
                "recording another — nothing changed"
            )
        removed = _date(fields, "removed_date")
        if removed < row["posted_date"]:
            raise ValueError(
                f"removed_date {removed} is before the posted date "
                f"{row['posted_date']} of entry {row['reference']} — "
                "refused, nothing changed"
            )
        history = (row["history"] + f"\nremoved {removed}").strip()
        update_entry(self.conn, "signage", ("removed_date", "history"), (removed, history), entry_id)


@archived_guard("signage", "withdraw_signage_removal")
def _withdraw_signage_removal(self: Store, entry_id: int, reason: str) -> None:
    with self.immediate():
        row = standing_entry(_get_signage(self, entry_id), "signage")
        reason = _reason(reason)
        if not row["removed_date"]:
            raise ValueError(
                f"entry {row['reference']} has no removal recorded; there is nothing to withdraw — nothing changed"
            )
        history = (row["history"] + f"\nremoval withdrawn (was {row['removed_date']}): {reason}").strip()
        self.conn.execute(
            "UPDATE signage SET removed_date=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("signage", "correct_signage")
def _correct_signage(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_signage(self, entry_id), "signage")
        location = _required(fields, "location")
        description = _required(fields, "description")
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected location/description (was {row['location']}: {row['description']}): {reason}"
        ).strip()
        update_entry(
            self.conn, "signage", ("location", "description", "history"), (location, description, history), entry_id
        )


@archived_guard("signage", "set_signage_status")
def _set_signage_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "signage", _get_signage(self, entry_id), status, reason, "signage")


def signage_standing(row: dict[str, Any], as_of: date | None) -> str:
    """Named standing of one sign at the chosen as-of date."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["removed_date"]:
        return f"removed {row['removed_date']} (posted {row['posted_date']}, GCC 15.3)"
    if row["basis"] != "no_basis":
        return f"standing on basis {row['basis']} ({row['basis_reference']}) since {row['posted_date']} (GCC 15.3)"
    if as_of is None:
        return (
            f"posted {row['posted_date']} with no basis — prohibited by GCC 15.3; choose an as_of date to judge its age"
        )
    days = (as_of - date.fromisoformat(row["posted_date"])).days
    return (
        f"posted {row['posted_date']} with no basis — prohibited by "
        f"GCC 15.3, standing {days} days at {as_of.isoformat()}; "
        "remove it or obtain the Employer's approval"
    )


def _signage_totals(self: Store, contract_id: int) -> dict[str, int]:
    totals = {"standing": 0, "with_basis": 0, "without_basis": 0, "removed": 0}
    rows = [r for r in _list_signage(self, contract_id) if r["status"] == "standing"]
    for row in rows:
        totals["standing"] += 1
        if row["removed_date"]:
            totals["removed"] += 1
        elif row["basis"] == "no_basis":
            totals["without_basis"] += 1
        else:
            totals["with_basis"] += 1
    return totals
