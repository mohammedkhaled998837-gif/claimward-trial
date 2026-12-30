"""Contractor design parts register (SPD GCC 15.1-15.2).

The Contractor shall construct and install the Works in
accordance with the Specification and Drawings (GCC 15.1).  If
the Contract specifies that the Contractor shall design any
part of the permanent Works, the Contractor shall take into
account the Employer's requirements which may include, if
stated in the Specification: (a) designing structural elements
taking climate change considerations into account, (b)
applying universal access, and (c) considering incremental
risks of public exposure to operational accidents or natural
hazards, including extreme weather (GCC 15.2).

Each entry names the part, its Specification and Drawings
references, and its basis chosen explicitly -- contractor
design specified by the Contract (15.2) or construct per
Specification and Drawings only (15.1) -- never defaulted.
For a design part each of (a)/(b)/(c) is chosen explicitly as
stated or not stated in the Specification; a stated
consideration must name its Specification clause and a clause
named for a not-stated one is refused.  Considerations on a
construct-only entry are refused named.  A design part with
none stated is named as such; none is invented.  Correction
and cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_fields import reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

DESIGN_BASES = {
    "contractor_design": (
        "Contract specifies Contractor designs this part (GCC 15.2) — العقد بيحدد إن المقاول يصمم الجزء ده"
    ),
    "construct_only": (
        "construct and install per Specification and Drawings (GCC 15.1) — تنفيذ وتركيب حسب المواصفات والرسومات بس"
    ),
}

CONSIDERATIONS = {
    "climate": "climate change in structural design (GCC 15.2(a))",
    "access": "universal access (GCC 15.2(b))",
    "hazards": "incremental public-exposure risks (GCC 15.2(c))",
}


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "part",
    "specification_reference",
    "drawings_reference",
    "design_basis",
    "climate_clause",
    "access_clause",
    "hazards_clause",
)


def _considerations(fields: dict[str, Any], basis: str) -> dict[str, str]:
    """Validate (a)/(b)/(c) choices; return stated clause per key ('' if not)."""
    stated: dict[str, str] = {}
    for key, label in CONSIDERATIONS.items():
        choice = str(fields.get(f"{key}_stated") or "").strip()
        clause = str(fields.get(f"{key}_clause") or "").strip()
        if basis == "construct_only":
            if choice or clause:
                raise ValueError(
                    f"{key}_stated names {label}, but this entry is "
                    "construct-only under GCC 15.1; GCC 15.2 considerations "
                    "apply only where the Contract specifies Contractor "
                    "design — refused, nothing stored"
                )
            stated[key] = ""
            continue
        if choice not in ("yes", "no"):
            raise ValueError(
                f"{key}_stated must be chosen explicitly as yes or no "
                f"(got {choice!r}); whether {label} is stated in the "
                "Specification is never guessed — refused, nothing stored"
            )
        if choice == "yes" and not clause:
            raise ValueError(
                f"{key}_clause is required: {label} is stated in the "
                "Specification, so its clause must be named — refused, "
                "nothing stored"
            )
        if choice == "no" and clause:
            raise ValueError(
                f"{key}_clause {clause} named but {label} is not stated "
                "in the Specification; GCC 15.2 applies it only if "
                "stated — refused, nothing stored"
            )
        too_long = name_too_long(f"{key}_clause", clause) if clause else None
        if too_long:
            raise ValueError(too_long)
        stated[key] = clause
    return stated


def design_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["design_basis"] == "construct_only":
        return (
            f"{row['part']} constructed and installed in accordance with "
            f"{row['specification_reference']} and "
            f"{row['drawings_reference']} — GCC 15.1, no Contractor "
            "design specified for this part"
        )
    named = [f"{CONSIDERATIONS[key]} per {row[f'{key}_clause']}" for key in CONSIDERATIONS if row[f"{key}_clause"]]
    if not named:
        return (
            f"Contractor designs {row['part']} (GCC 15.2); none of "
            "GCC 15.2(a)-(c) is stated in the Specification for this "
            "part — none invented"
        )
    return f"Contractor designs {row['part']} taking into account " + "; ".join(named) + " — GCC 15.2"


def _list_design_parts(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM design_parts WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_design_part(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM design_parts WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_design_part(self, entry_id), "design part")


def _create_design_part(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        part = _required(fields, "part")
        specification_reference = _required(fields, "specification_reference")
        drawings_reference = _required(fields, "drawings_reference")
        basis = str(fields.get("design_basis") or "").strip()
        if basis not in DESIGN_BASES:
            raise ValueError(
                f"design_basis must be chosen explicitly as one of "
                f"{sorted(DESIGN_BASES)} (got {basis!r}); whether the "
                "Contract specifies Contractor design is never guessed "
                "— refused, nothing stored"
            )
        stated = _considerations(fields, basis)
        for row in _list_design_parts(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "design_parts",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                part,
                specification_reference,
                drawings_reference,
                basis,
                stated["climate"],
                stated["access"],
                stated["hazards"],
                f"{part} ({basis}), {specification_reference}, {drawings_reference}",
            ),
        )


def _correct_design_part(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        stated = _considerations(fields, row["design_basis"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected considerations (was climate={row['climate_clause']!r} "
            f"access={row['access_clause']!r} "
            f"hazards={row['hazards_clause']!r}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "design_parts",
            ("climate_clause", "access_clause", "hazards_clause", "history"),
            (stated["climate"], stated["access"], stated["hazards"], history),
            entry_id,
        )


def _set_design_part_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "design_parts", _get_design_part(self, entry_id), status, reason, "design part")


def _design_part_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_design_parts(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "design_parts": sum(1 for r in rows if r["design_basis"] == "contractor_design"),
        "construct_only": sum(1 for r in rows if r["design_basis"] == "construct_only"),
        "climate": sum(1 for r in rows if r["climate_clause"]),
        "access": sum(1 for r in rows if r["access_clause"]),
        "hazards": sum(1 for r in rows if r["hazards_clause"]),
        "with_considerations": sum(1 for r in rows if r["climate_clause"] or r["access_clause"] or r["hazards_clause"]),
    }
