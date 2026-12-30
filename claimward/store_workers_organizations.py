"""Workers' organizations register (SPD GCC 9.4.17).

Where the relevant labor laws recognize workers' rights to
form and join workers' organizations of their choosing and to
bargain collectively without interference, the Contractor
complies with those laws; legally established organizations
and legitimate representatives are respected and provided with
information needed for meaningful negotiation in a timely
manner.  Where the laws substantially restrict workers'
organizations, the Contractor enables alternative means for
personnel to express grievances and protect their rights
regarding working conditions and terms of employment, and
shall not seek to influence or control those alternative
means.  The Contractor shall not discriminate or retaliate
against personnel who participate, or seek to participate, in
such organizations and collective bargaining or alternative
mechanisms (GCC 9.4.17).

Each entry is one organization, representative body or
alternative means.  The law state is chosen explicitly, never
defaulted; the organization or means, the personnel group and
the labor-law reference are recorded as typed and no law is
invented.  Arrangement state is chosen explicitly: provided
carries the date and detail of the negotiation information
(recognizes) or of the alternative means enabled (restricts,
which also requires the explicit choice that the Contractor
does not influence or control it -- "no" is refused naming
the clause, and the choice itself is refused under
recognizes); not yet provided carries none of those fields
and is named against GCC 9.4.17, with no timely interval
invented.  Retaliation incident state is chosen explicitly:
none recorded, or occurred with its date, description and
the action taken, named against the clause.  Dates cannot
precede the effective date.  Correction of the arrangement
and cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import choice_field, date_field, incident_state_field, reason_text, required_field
from .store_identity import name_too_long
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

LAW_STATES = {
    "recognizes": "labor laws recognize workers' organizations — القوانين تعترف بمنظمات العمال",
    "substantially_restricts": "labor laws substantially restrict workers' organizations — القوانين تقيّد منظمات العمال جدًا",
}


_required = required_field


_reason = reason_text
_incident = incident_state_field


_date = partial(date_field, parser="iso")


_choice = partial(choice_field, style="dict_never_guessed")


ENTRY_FIELDS = (
    "reference",
    "law_state",
    "organization_name",
    "personnel_group",
    "law_reference",
    "effective_date",
    "arrangement_state",
    "arrangement_date",
    "arrangement_detail",
    "not_influenced",
    "incident_state",
    "incident_date",
    "incident_description",
    "incident_action",
)


def _arrangement(fields: dict[str, Any], law_state: str, effective_date: str) -> tuple[str, str, str, str]:
    state = str(fields.get("arrangement_state") or "").strip()
    if state not in ("provided", "not_yet"):
        raise ValueError(
            f"arrangement_state must be chosen explicitly as provided or "
            f"not_yet (got {state!r}); provision is never assumed — "
            "refused, nothing stored"
        )
    arrangement_date = _date(fields, "arrangement_date", required=False)
    detail = str(fields.get("arrangement_detail") or "").strip()
    not_influenced = str(fields.get("not_influenced") or "").strip()
    if state == "provided" and (not arrangement_date or not detail):
        raise ValueError("provided requires arrangement_date and arrangement_detail together — refused, nothing stored")
    if state == "not_yet" and (arrangement_date or detail or not_influenced):
        raise ValueError(
            "not yet provided carries no arrangement_date, "
            "arrangement_detail or not_influenced; name it provided "
            "or clear all three — refused, nothing stored"
        )
    if law_state == "substantially_restricts" and state == "provided":
        if not_influenced == "no":
            raise ValueError(
                "the Contractor shall not seek to influence or control "
                "the alternative means (GCC 9.4.17) — refused, nothing stored"
            )
        if not_influenced != "yes":
            raise ValueError(
                "not_influenced must be chosen explicitly as yes for "
                "alternative means under GCC 9.4.17 — refused, nothing stored"
            )
    if law_state == "recognizes" and not_influenced:
        raise ValueError(
            "not_influenced applies only where labor laws substantially "
            "restrict workers' organizations; clear it — refused, nothing stored"
        )
    if arrangement_date and arrangement_date < effective_date:
        raise ValueError(
            f"arrangement_date {arrangement_date} is before effective_date {effective_date} — refused, nothing stored"
        )
    too_long = name_too_long("arrangement_detail", detail) if detail else None
    if too_long:
        raise ValueError(too_long)
    return state, arrangement_date, detail, not_influenced


def workers_organizations_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    parts = []
    if row["arrangement_state"] == "provided":
        what = (
            "negotiation information provided"
            if row["law_state"] == "recognizes"
            else "alternative means enabled, not influenced or controlled by the Contractor"
        )
        parts.append(f"{what} {row['arrangement_date']}: {row['arrangement_detail']}")
    else:
        parts.append(
            f"not yet provided since {row['effective_date']} against GCC 9.4.17 — "
            "the clause states no timely interval and none is invented"
        )
    if row["incident_state"] == "occurred":
        parts.append(
            f"discrimination or retaliation occurred {row['incident_date']} against GCC 9.4.17: "
            f"{row['incident_description']}; action taken: {row['incident_action']}"
        )
    else:
        parts.append("no discrimination or retaliation recorded")
    return (
        f"{row['reference']} {row['organization_name']} ({row['personnel_group']}, "
        f"{row['law_state']}): " + "; ".join(parts)
    )


def _list_workers_organizations(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM workers_organizations WHERE contract_id=? ORDER BY effective_date, reference, id",
            (contract_id,),
        )
    ]


def _get_workers_organizations(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM workers_organizations WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_workers_organizations(self, entry_id), "workers' organizations")


def _create_workers_organizations(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        law_state = _choice(fields, "law_state", LAW_STATES)
        organization_name = _required(fields, "organization_name")
        personnel_group = _required(fields, "personnel_group")
        law_reference = _required(fields, "law_reference")
        effective_date = _date(fields, "effective_date", required=True)
        arrangement_state, arrangement_date, arrangement_detail, not_influenced = _arrangement(
            fields, law_state, effective_date
        )
        incident_state, incident_date, incident_description, incident_action = _incident(fields, effective_date)
        refuse_duplicate_reference(_list_workers_organizations(self, contract_id), reference)
        history = (
            f"{organization_name} for {personnel_group} ({law_state}, "
            f"{law_reference}) from {effective_date}; arrangement "
            f"{arrangement_state}; incident {incident_state}"
        )
        return insert_entry(
            self.conn,
            "workers_organizations",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                law_state,
                organization_name,
                personnel_group,
                law_reference,
                effective_date,
                arrangement_state,
                arrangement_date,
                arrangement_detail,
                not_influenced,
                incident_state,
                incident_date,
                incident_description,
                incident_action,
                history,
            ),
        )


def _correct_workers_organizations(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        arrangement_state, arrangement_date, arrangement_detail, not_influenced = _arrangement(
            fields, row["law_state"], row["effective_date"]
        )
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected arrangement (was {row['arrangement_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "workers_organizations",
            ("arrangement_state", "arrangement_date", "arrangement_detail", "not_influenced", "history"),
            (arrangement_state, arrangement_date, arrangement_detail, not_influenced, history),
            entry_id,
        )


def _set_workers_organizations_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "workers_organizations",
            _get_workers_organizations(self, entry_id),
            status,
            reason,
            "workers' organizations",
        )


def _workers_organizations_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_workers_organizations(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "recognizes": sum(1 for r in rows if r["law_state"] == "recognizes"),
        "substantially_restricts": sum(1 for r in rows if r["law_state"] == "substantially_restricts"),
        "provided": sum(1 for r in rows if r["arrangement_state"] == "provided"),
        "not_yet": sum(1 for r in rows if r["arrangement_state"] == "not_yet"),
        "none": sum(1 for r in rows if r["incident_state"] == "none"),
        "occurred": sum(1 for r in rows if r["incident_state"] == "occurred"),
    }
