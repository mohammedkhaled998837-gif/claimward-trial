"""Facilities for staff and labor register (SPD GCC 9.4.6).

Except as otherwise stated in the Specification, the Contractor
shall provide and maintain all necessary accommodation and
welfare facilities for the Contractor's Personnel.  If stated in
the Specification, the Contractor shall give access to or
provide services that accommodate the physical, social and
cultural needs of the Contractor's Personnel.  The Contractor
shall also provide similar facilities for the Employer's
Personnel if stated in the Specification (GCC 9.4.6).

Each entry names its kind, beneficiary and basis chosen
explicitly, never defaulted.  Facilities for the Employer's
Personnel and needs services require the Specification basis
with its reference; a Specification reference on the
Contractor's-duty basis is refused.  A needs type is required
for a needs service and refused otherwise.  A provided date is
optional: absent means awaiting provision, named as such -- the
clause states no date and none is invented.  A last maintenance
check date requires a provided date and is not before it.
Correction and cancel/restore need a written reason and history
is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import date_field, reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

FACILITY_KINDS = {
    "accommodation": "accommodation facility — مرفق إقامة",
    "welfare": "welfare facility — مرفق رفاهية",
    "needs_service": (
        "service accommodating physical, social or cultural needs — خدمة احتياجات بدنية أو اجتماعية أو ثقافية"
    ),
}

BENEFICIARIES = {
    "contractor_personnel": "Contractor's Personnel — أفراد المقاول",
    "employer_personnel": "Employer's Personnel — أفراد صاحب العمل",
}

BASES = {
    "contractor_duty": "necessary facility the Contractor provides and maintains — مرفق لازم على المقاول",
    "specification": "as stated in the Specification — كما هو منصوص في المواصفات",
}

NEEDS_TYPES = {
    "physical": "physical needs — احتياجات بدنية",
    "social": "social needs — احتياجات اجتماعية",
    "cultural": "cultural needs — احتياجات ثقافية",
}


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso", required=False)


ENTRY_FIELDS = (
    "reference",
    "facility_kind",
    "beneficiary",
    "description",
    "place",
    "capacity",
    "basis",
    "spec_reference",
    "needs_type",
    "provided_date",
    "last_checked_date",
)


def _provision(fields: dict[str, Any]) -> tuple[str, str]:
    provided_date = _date(fields, "provided_date")
    last_checked_date = _date(fields, "last_checked_date")
    if last_checked_date and not provided_date:
        raise ValueError(
            "last_checked_date named but no provided_date: GCC 9.4.6 "
            "maintenance is of a facility provided, so a check date "
            "without provision is refused — nothing stored"
        )
    if provided_date and last_checked_date and last_checked_date < provided_date:
        raise ValueError(
            f"last_checked_date {last_checked_date} is before "
            f"provided_date {provided_date}; a facility cannot be "
            "checked for maintenance before it is provided — refused, "
            "nothing stored"
        )
    return provided_date, last_checked_date


def staff_facility_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    kind = FACILITY_KINDS.get(row["facility_kind"], row["facility_kind"])
    who = BENEFICIARIES.get(row["beneficiary"], row["beneficiary"])
    if row["provided_date"]:
        checked = f", last maintenance check {row['last_checked_date']}" if row["last_checked_date"] else ""
        return (
            f"{kind} for {who}: provided {row['provided_date']} at {row['place']}, capacity {row['capacity']}{checked}"
        )
    return (
        f"{kind} for {who}: awaiting provision at {row['place']}, "
        f"capacity {row['capacity']} — GCC 9.4.6 requires the facility; "
        "no date is stated in the clause"
    )


def _list_staff_facilities(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM staff_facilities WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_staff_facility(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM staff_facilities WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_staff_facility(self, entry_id), "staff facility")


def _create_staff_facility(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = str(fields.get("facility_kind") or "").strip()
        if kind not in FACILITY_KINDS:
            raise ValueError(
                f"facility_kind must be chosen explicitly as one of "
                f"{sorted(FACILITY_KINDS)} (got {kind!r}); which GCC 9.4.6 "
                "facility this is is never guessed — refused, nothing stored"
            )
        beneficiary = str(fields.get("beneficiary") or "").strip()
        if beneficiary not in BENEFICIARIES:
            raise ValueError(
                f"beneficiary must be chosen explicitly as one of "
                f"{sorted(BENEFICIARIES)} (got {beneficiary!r}) — refused, nothing stored"
            )
        description = _required(fields, "description")
        place = _required(fields, "place")
        capacity_text = str(fields.get("capacity") or "").strip()
        if not capacity_text.isdigit() or int(capacity_text) <= 0:
            raise ValueError(
                f"capacity {capacity_text!r} is not a positive whole number of personnel — refused, nothing stored"
            )
        capacity = int(capacity_text)
        basis = str(fields.get("basis") or "").strip()
        if basis not in BASES:
            raise ValueError(
                f"basis must be chosen explicitly as one of {sorted(BASES)} (got {basis!r}) — refused, nothing stored"
            )
        spec_reference = str(fields.get("spec_reference") or "").strip()
        if basis == "specification":
            if not spec_reference:
                raise ValueError(
                    "spec_reference is required with the Specification "
                    "basis: name where the Specification states it "
                    "— refused, nothing stored"
                )
            too_long = name_too_long("spec_reference", spec_reference)
            if too_long:
                raise ValueError(too_long)
        elif spec_reference:
            raise ValueError(
                "spec_reference named but the basis is the Contractor's "
                "duty, not stated in the Specification — refused, nothing stored"
            )
        if beneficiary == "employer_personnel" and basis != "specification":
            raise ValueError(
                "GCC 9.4.6 facilities for the Employer's Personnel are "
                "provided if stated in the Specification; recording one "
                "without that basis is refused — nothing stored"
            )
        needs_type = str(fields.get("needs_type") or "").strip()
        if kind == "needs_service":
            if basis != "specification":
                raise ValueError(
                    "GCC 9.4.6 services accommodating physical, social "
                    "and cultural needs are given if stated in the "
                    "Specification; recording one without that basis "
                    "is refused — nothing stored"
                )
            if needs_type not in NEEDS_TYPES:
                raise ValueError(
                    f"needs_type must be chosen explicitly as one of "
                    f"{sorted(NEEDS_TYPES)} (got {needs_type!r}) — refused, nothing stored"
                )
        elif needs_type:
            raise ValueError(
                "needs_type named but this is not a needs service; "
                "GCC 9.4.6 states physical, social and cultural needs "
                "only for those services — refused, nothing stored"
            )
        provided_date, last_checked_date = _provision(fields)
        for row in _list_staff_facilities(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "staff_facilities",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                beneficiary,
                description,
                place,
                capacity,
                basis,
                spec_reference,
                needs_type,
                provided_date,
                last_checked_date,
                f"{description} ({kind} for {beneficiary}, capacity {capacity})"
                + (f"; provided {provided_date}" if provided_date else "; awaiting provision"),
            ),
        )


def _correct_staff_facility(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        provided_date, last_checked_date = _provision(fields)
        reason = _reason(str(fields.get("reason") or ""))
        was = f"provided {row['provided_date']}" if row["provided_date"] else "awaiting provision"
        history = (row["history"] + f"\ncorrected provision (was {was}): {reason}").strip()
        update_entry(
            self.conn,
            "staff_facilities",
            ("provided_date", "last_checked_date", "history"),
            (provided_date, last_checked_date, history),
            entry_id,
        )


def _set_staff_facility_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "staff_facilities", _get_staff_facility(self, entry_id), status, reason, "staff facility"
        )


def _staff_facilities_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_staff_facilities(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "provided": sum(1 for r in rows if r["provided_date"]),
        "awaiting": sum(1 for r in rows if not r["provided_date"]),
        "contractor_personnel": sum(1 for r in rows if r["beneficiary"] == "contractor_personnel"),
        "employer_personnel": sum(1 for r in rows if r["beneficiary"] == "employer_personnel"),
        "accommodation": sum(1 for r in rows if r["facility_kind"] == "accommodation"),
        "welfare": sum(1 for r in rows if r["facility_kind"] == "welfare"),
        "needs_service": sum(1 for r in rows if r["facility_kind"] == "needs_service"),
        "provided_capacity": sum(int(r["capacity"]) for r in rows if r["provided_date"]),
    }
