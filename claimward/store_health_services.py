"""Health services register (Appendix B(g)).

Progress reports include health services: provider of
health services, information and/or training, location of
clinic, number of non-safety disease or illness treatments
and diagnoses (no names to be provided) (Appendix B(g)).

Each entry is one provider/clinic in one reporting period:
the reference, provider, clinic location and reporting
period are recorded as typed, treatment and diagnosis
counts as typed whole numbers (zero allowed; negative or
non-whole refused named), and no patient names are
recorded.  Information/training state is chosen
explicitly, never defaulted: provided carries the
information and/or training as typed; not_yet carries no
text and is named information/training not yet recorded
against Appendix B(g), and no period is invented.
Correction of the counts and state and cancel/restore need
a written reason and history is preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_fields import reason_text, required_field, whole_field
from .store_identity import reason_too_long
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

_STATES = ("provided", "not_yet")


_required = required_field


_reason = reason_text


_count = whole_field


ENTRY_FIELDS = (
    "reference",
    "provider",
    "clinic_location",
    "reporting_period",
    "treatments",
    "diagnoses",
    "info_state",
    "info_training",
)


def _info(fields: dict[str, Any]) -> tuple[str, str]:
    state = str(fields.get("info_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"info_state must be chosen explicitly as provided "
            f"or not_yet (got {state!r}); the information/training "
            "standing is never assumed — refused, nothing stored"
        )
    text = str(fields.get("info_training") or "").strip()
    if state == "not_yet":
        if text:
            raise ValueError(
                "not_yet carries no information/training text; name it provided or clear the text — refused, nothing stored"
            )
        return state, ""
    if not text:
        raise ValueError(
            "provided requires the information and/or training as typed (Appendix B(g)) — refused, nothing stored"
        )
    too_long = reason_too_long("info_training", text)
    if too_long:
        raise ValueError(too_long)
    return state, text


def health_service_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = (
        f"{row['reference']} {row['provider']} clinic at {row['clinic_location']} "
        f"{row['reporting_period']} treatments {row['treatments']} "
        f"diagnoses {row['diagnoses']} (no names provided)"
    )
    if row["info_state"] == "provided":
        return f"{head} — information/training: {row['info_training']} (Appendix B(g))"
    return f"{head} — information/training not yet recorded (Appendix B(g))"


def _list_health_services(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM health_services WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_health_service(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM health_services WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_health_service(self, entry_id), "health services")


def _create_health_service(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        provider = _required(fields, "provider")
        clinic_location = _required(fields, "clinic_location")
        reporting_period = _required(fields, "reporting_period")
        treatments = _count(fields, "treatments")
        diagnoses = _count(fields, "diagnoses")
        state, text = _info(fields)
        refuse_duplicate_reference(_list_health_services(self, contract_id), reference)
        history = (
            f"provider {provider}; clinic {clinic_location}; period {reporting_period}; "
            f"treatments {treatments}; diagnoses {diagnoses}; info {state}"
        )
        return insert_entry(
            self.conn,
            "health_services",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                provider,
                clinic_location,
                reporting_period,
                treatments,
                diagnoses,
                state,
                text,
                history,
            ),
        )


def _correct_health_service(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        treatments = _count(fields, "treatments")
        diagnoses = _count(fields, "diagnoses")
        state, text = _info(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected counts/info (was treatments {row['treatments']} "
            f"diagnoses {row['diagnoses']} info {row['info_state']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "health_services",
            ("treatments", "diagnoses", "info_state", "info_training", "history"),
            (treatments, diagnoses, state, text, history),
            entry_id,
        )


def _set_health_service_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "health_services", _get_health_service(self, entry_id), status, reason, "health services"
        )


def _health_service_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_health_services(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "treatments": sum(int(r["treatments"]) for r in rows),
        "diagnoses": sum(int(r["diagnoses"]) for r in rows),
        "provided": sum(1 for r in rows if r["info_state"] == "provided"),
        "not_yet": sum(1 for r in rows if r["info_state"] == "not_yet"),
    }
