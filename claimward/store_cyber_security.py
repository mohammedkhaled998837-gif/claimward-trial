"""Cyber security measures register (SPD GCC 66.1).

Pursuant to the PCC, the Contractor, including its
Subcontractors/suppliers/manufacturers, shall take all technical
and organizational measures necessary to protect the information
technology systems and data used in connection with the Contract,
and shall use all reasonable efforts to establish, maintain,
implement and comply with reasonable information technology,
information security, cyber security and data protection controls,
policies and procedures, including oversight, access controls,
encryption, technological and physical safeguards and business
continuity/disaster recovery and security plans, designed to
protect against breach, destruction, loss, unauthorized
distribution, use or access, disablement, misappropriation,
modification or other compromise or misuse (GCC 66.1).

Each entry names the party (kind chosen explicitly: contractor,
subcontractor, supplier or manufacturer), the system or data
protected, whether the measure is technical or organizational,
its control area from the GCC 66.1 list (an unlisted area must
be named as other; a name on a listed area is refused), the
stage reached (established, maintained, implemented or complied
with) with its date, the threat it protects against, and the PCC
reference it is taken pursuant to.  Nothing is defaulted or
guessed.  Correction and cancel/restore need a written reason
and history is preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import field_date, identity_key, name_too_long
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

PARTY_KINDS = {
    "contractor": "Contractor",
    "subcontractor": "Subcontractor",
    "supplier": "supplier",
    "manufacturer": "manufacturer",
}

MEASURE_KINDS = {
    "technical": "technical measure",
    "organizational": "organizational measure",
}

CONTROL_AREAS = {
    "oversight": "oversight",
    "access_controls": "access controls",
    "encryption": "encryption",
    "technological_safeguards": "technological safeguards",
    "physical_safeguards": "physical safeguards",
    "business_continuity_disaster_recovery": "business continuity/disaster recovery",
    "security_plans": "security plans",
    "other": "other control area, named",
}

STAGES = {
    "established": "established",
    "maintained": "maintained",
    "implemented": "implemented",
    "complied_with": "complied with",
}

THREATS = {
    "breach": "breach",
    "destruction": "destruction",
    "loss": "loss",
    "unauthorized_distribution": "unauthorized distribution",
    "unauthorized_use": "unauthorized use",
    "unauthorized_access": "unauthorized access",
    "disablement": "disablement",
    "misappropriation": "misappropriation",
    "modification": "modification",
    "other_compromise_misuse": "other compromise or misuse",
}


_required = required_field


ENTRY_FIELDS = (
    "reference",
    "party_kind",
    "party_name",
    "system_or_data",
    "measure_kind",
    "control_area",
    "other_area_name",
    "stage",
    "stage_date",
    "threat",
    "pcc_reference",
    "description",
)


def _choice(fields: dict[str, Any], name: str, choices: dict[str, str]) -> str:
    value = str(fields.get(name) or "").strip()
    if value not in choices:
        raise ValueError(
            f"{name} must be chosen explicitly as one of {sorted(choices)} "
            f"(got {value!r}); GCC 66.1 leaves it to the record, never "
            "guessed — refused, nothing stored"
        )
    return value


_reason = reason_text


def _area(fields: dict[str, Any]) -> tuple[str, str]:
    area = _choice(fields, "control_area", CONTROL_AREAS)
    other_name = str(fields.get("other_area_name") or "").strip()
    if area == "other" and not other_name:
        raise ValueError(
            "other_area_name is required: GCC 66.1 lists its control "
            "areas with 'including', so an unlisted area must be named "
            "— refused, nothing stored"
        )
    if area != "other" and other_name:
        raise ValueError(
            f"other_area_name {other_name} named but control_area is the "
            f"listed {CONTROL_AREAS[area]}; name an area only when it is "
            "other — refused, nothing stored"
        )
    too_long = name_too_long("other_area_name", other_name) if other_name else None
    if too_long:
        raise ValueError(too_long)
    return area, other_name


def cyber_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    area = row["other_area_name"] or CONTROL_AREAS[row["control_area"]]
    return (
        f"{row['party_name']} ({PARTY_KINDS[row['party_kind']]}) — "
        f"{MEASURE_KINDS[row['measure_kind']]}: {area} "
        f"{STAGES[row['stage']]} on {row['stage_date']}, protecting "
        f"{row['system_or_data']} against {THREATS[row['threat']]} "
        f"pursuant to {row['pcc_reference']} — GCC 66.1"
    )


def _list_cyber_security(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "cyber_security_measures", contract_id, "reference")


def _get_cyber_security(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "cyber_security_measures", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_cyber_security(self, entry_id), "cyber security")


@archived_guard("contract", "create_cyber_security")
def _create_cyber_security(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        party_kind = _choice(fields, "party_kind", PARTY_KINDS)
        party_name = _required(fields, "party_name")
        system_or_data = _required(fields, "system_or_data")
        measure_kind = _choice(fields, "measure_kind", MEASURE_KINDS)
        area, other_name = _area(fields)
        stage = _choice(fields, "stage", STAGES)
        stage_date = field_date(fields, "stage_date", required=True)
        threat = _choice(fields, "threat", THREATS)
        pcc_reference = _required(fields, "pcc_reference")
        description = _required(fields, "description")
        for row in _list_cyber_security(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "cyber_security_measures",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                party_kind,
                party_name,
                system_or_data,
                measure_kind,
                area,
                other_name,
                stage,
                stage_date.isoformat() if stage_date else "",
                threat,
                pcc_reference,
                description,
                f"{party_name} ({party_kind}), {measure_kind} {area}, "
                f"{stage} {stage_date}, vs {threat}, {pcc_reference}",
            ),
        )


@archived_guard("cyber_security", "correct_cyber_security")
def _correct_cyber_security(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        stage = _choice(fields, "stage", STAGES)
        stage_date = field_date(fields, "stage_date", required=True)
        description = _required(fields, "description")
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected stage (was {row['stage']} {row['stage_date']}, "
            f"{row['description']!r}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "cyber_security_measures",
            ("stage", "stage_date", "description", "history"),
            (stage, stage_date.isoformat() if stage_date else "", description, history),
            entry_id,
        )


@archived_guard("cyber_security", "set_cyber_security_status")
def _set_cyber_security_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "cyber_security_measures", _get_cyber_security(self, entry_id), status, reason, "cyber security"
        )


def _cyber_security_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_cyber_security(self, contract_id) if r["status"] == "standing"]
    listed = {r["control_area"] for r in rows if r["control_area"] != "other"}
    totals: dict[str, Any] = {"standing": len(rows)}
    for kind in PARTY_KINDS:
        totals[kind] = sum(1 for r in rows if r["party_kind"] == kind)
    for kind in MEASURE_KINDS:
        totals[kind] = sum(1 for r in rows if r["measure_kind"] == kind)
    totals["areas_covered"] = len(listed)
    totals["areas_listed"] = len(CONTROL_AREAS) - 1
    return totals
