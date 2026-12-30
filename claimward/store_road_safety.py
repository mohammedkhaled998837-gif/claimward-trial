"""Road safety register (SPD GCC 9.3).

The Contractor shall take all necessary safety measures to avoid
the occurrence of incidents and injuries to any third party
associated with the use, if any, of Equipment on public roads or
other public infrastructure.  The Contractor shall monitor road
safety incidents and accidents to identify negative safety issues
and establish and implement necessary measures to resolve them
(GCC 9.3).

Each entry is one equipment use on a public road or other public
infrastructure: the equipment, road or place, third parties
exposed and safety measure as typed, and its effective date.
Monitoring state is chosen explicitly: monitored carries its
date and findings; not yet monitored carries neither and is
named as such, because the clause states no monitoring interval
and none is invented.  Incident state is chosen explicitly:
none, or occurred with its form chosen from the clause's two
words (incident / accident), date and description, and a
resolution state chosen explicitly: implemented carries its
date and the measure established, not yet implemented carries
neither and is named against GCC 9.3.  Correction of the
monitoring and resolution states and cancel/restore need a
written reason and history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import date_field, reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

INCIDENT_FORMS = {
    "incident": "incident — واقعة",
    "accident": "accident — حادثة",
}


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso", blank_is_invalid=True)


ENTRY_FIELDS = (
    "reference",
    "equipment",
    "road_place",
    "third_parties",
    "safety_measure",
    "effective_date",
    "monitoring_state",
    "monitoring_date",
    "monitoring_findings",
    "incident_state",
    "incident_form",
    "incident_date",
    "incident_description",
    "resolution_state",
    "resolution_date",
    "resolution_measure",
)


def _monitoring(fields: dict[str, Any], effective_date: str) -> tuple[str, str, str]:
    state = str(fields.get("monitoring_state") or "").strip()
    if state not in ("monitored", "not_yet"):
        raise ValueError(
            f"monitoring_state must be chosen explicitly as monitored or "
            f"not_yet (got {state!r}); GCC 9.3 monitoring is never "
            "assumed — refused, nothing stored"
        )
    when = str(fields.get("monitoring_date") or "").strip()
    findings = str(fields.get("monitoring_findings") or "").strip()
    if state == "not_yet" and (when or findings):
        raise ValueError(
            "not yet monitored carries no monitoring_date or "
            "monitoring_findings; name it monitored or clear both — "
            "refused, nothing stored"
        )
    if state == "monitored":
        if not when or not findings:
            raise ValueError(
                "monitored requires monitoring_date and monitoring_findings together — refused, nothing stored"
            )
        _date(fields, "monitoring_date")
        if when < effective_date:
            raise ValueError(
                f"monitoring_date {when} is before effective_date {effective_date} — refused, nothing stored"
            )
        too_long = name_too_long("monitoring_findings", findings)
        if too_long:
            raise ValueError(too_long)
    return state, when, findings


def _resolution(fields: dict[str, Any], incident_date: str) -> tuple[str, str, str]:
    state = str(fields.get("resolution_state") or "").strip()
    if state not in ("implemented", "not_yet"):
        raise ValueError(
            f"resolution_state must be chosen explicitly as implemented "
            f"or not_yet (got {state!r}); GCC 9.3 measures to resolve "
            "are never assumed — refused, nothing stored"
        )
    when = str(fields.get("resolution_date") or "").strip()
    measure = str(fields.get("resolution_measure") or "").strip()
    if state == "not_yet" and (when or measure):
        raise ValueError(
            "not yet implemented carries no resolution_date or "
            "resolution_measure; name it implemented or clear both — "
            "refused, nothing stored"
        )
    if state == "implemented":
        if not when or not measure:
            raise ValueError(
                "implemented requires resolution_date and resolution_measure together — refused, nothing stored"
            )
        _date(fields, "resolution_date")
        if when < incident_date:
            raise ValueError(
                f"resolution_date {when} is before incident_date {incident_date} — refused, nothing stored"
            )
        too_long = name_too_long("resolution_measure", measure)
        if too_long:
            raise ValueError(too_long)
    return state, when, measure


def _incident(fields: dict[str, Any], effective_date: str) -> tuple[str, str, str, str, str, str, str]:
    state = str(fields.get("incident_state") or "").strip()
    if state not in ("none", "occurred"):
        raise ValueError(
            f"incident_state must be chosen explicitly as none or "
            f"occurred (got {state!r}); GCC 9.3 incidents are never "
            "assumed — refused, nothing stored"
        )
    form = str(fields.get("incident_form") or "").strip()
    when = str(fields.get("incident_date") or "").strip()
    description = str(fields.get("incident_description") or "").strip()
    if state == "none":
        if form or when or description:
            raise ValueError(
                "no incident carries no incident_form, incident_date or "
                "incident_description; name it occurred or clear all "
                "three — refused, nothing stored"
            )
        if (
            str(fields.get("resolution_state") or "").strip()
            or str(fields.get("resolution_date") or "").strip()
            or str(fields.get("resolution_measure") or "").strip()
        ):
            raise ValueError(
                "no incident carries no resolution_state, resolution_date "
                "or resolution_measure — refused, nothing stored"
            )
        return state, form, when, description, "", "", ""
    if form not in INCIDENT_FORMS:
        raise ValueError(
            f"incident_form must be chosen explicitly as one of "
            f"{sorted(INCIDENT_FORMS)} (got {form!r}); the clause's "
            "two words are never guessed — refused, nothing stored"
        )
    if not when or not description:
        raise ValueError("occurred requires incident_date and incident_description together — refused, nothing stored")
    _date(fields, "incident_date")
    if when < effective_date:
        raise ValueError(f"incident_date {when} is before effective_date {effective_date} — refused, nothing stored")
    too_long = name_too_long("incident_description", description)
    if too_long:
        raise ValueError(too_long)
    resolution = _resolution(fields, when)
    return state, form, when, description, *resolution


def road_safety_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    monitoring = (
        f"monitored {row['monitoring_date']}: {row['monitoring_findings']}"
        if row["monitoring_state"] == "monitored"
        else "not yet monitored — GCC 9.3 states no monitoring interval"
    )
    if row["incident_state"] == "occurred":
        resolution = (
            f"resolution implemented {row['resolution_date']}: {row['resolution_measure']}"
            if row["resolution_state"] == "implemented"
            else "resolution not yet implemented against GCC 9.3"
        )
        return (
            f"{monitoring}; {INCIDENT_FORMS[row['incident_form']]} "
            f"{row['incident_date']}: {row['incident_description']} — {resolution}"
        )
    return f"{monitoring}; no incident recorded"


def _list_road_safety(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM road_safety WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_road_safety(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM road_safety WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_road_safety(self, entry_id), "road safety")


def _create_road_safety(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        equipment = _required(fields, "equipment")
        road_place = _required(fields, "road_place")
        third_parties = _required(fields, "third_parties")
        safety_measure = _required(fields, "safety_measure")
        effective_date = _date(fields, "effective_date")
        monitoring = _monitoring(fields, effective_date)
        incident = _incident(fields, effective_date)
        for row in _list_road_safety(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "road_safety",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                equipment,
                road_place,
                third_parties,
                safety_measure,
                effective_date,
                *monitoring,
                *incident,
                f"{equipment} ({road_place})"
                + (
                    f"; monitored {monitoring[1]}: {monitoring[2]}"
                    if monitoring[0] == "monitored"
                    else "; not_yet monitored"
                )
                + (
                    f"; {incident[1]} {incident[2]} resolution {incident[4]}"
                    if incident[0] == "occurred"
                    else "; no incident"
                ),
            ),
        )


def _correct_road_safety(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        monitoring = _monitoring(fields, row["effective_date"])
        if row["incident_state"] == "occurred":
            resolution = _resolution(fields, row["incident_date"])
        else:
            if (
                str(fields.get("resolution_state") or "").strip()
                or str(fields.get("resolution_date") or "").strip()
                or str(fields.get("resolution_measure") or "").strip()
            ):
                raise ValueError(
                    "no incident carries no resolution_state, resolution_date "
                    "or resolution_measure — refused, nothing stored"
                )
            resolution = ("", "", "")
        reason = _reason(str(fields.get("reason") or ""))
        was = (
            f"monitored {row['monitoring_date']}: {row['monitoring_findings']}"
            if row["monitoring_state"] == "monitored"
            else "not_yet monitored"
        )
        if row["incident_state"] == "occurred":
            was += f"; resolution {row['resolution_state']}"
        history = (row["history"] + f"\ncorrected (was {was}): {reason}").strip()
        self.conn.execute(
            "UPDATE road_safety SET monitoring_state=?, monitoring_date=?,"
            " monitoring_findings=?, resolution_state=?, resolution_date=?,"
            " resolution_measure=?, history=? WHERE id=?",
            (*monitoring, *resolution, history, entry_id),
        )
        self.conn.commit()


def _set_road_safety_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "road_safety", _get_road_safety(self, entry_id), status, reason, "road safety")


def _road_safety_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_road_safety(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "monitored": sum(1 for r in rows if r["monitoring_state"] == "monitored"),
        "not_yet": sum(1 for r in rows if r["monitoring_state"] != "monitored"),
        "incidents": sum(1 for r in rows if r["incident_state"] == "occurred"),
        "none": sum(1 for r in rows if r["incident_state"] != "occurred"),
        "resolved": sum(1 for r in rows if r["resolution_state"] == "implemented"),
        "unresolved": sum(
            1 for r in rows if r["incident_state"] == "occurred" and r["resolution_state"] != "implemented"
        ),
    }
