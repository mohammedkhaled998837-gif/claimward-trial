"""Foreign personnel register (SPD GCC 9.4.3).

The Contractor may bring into the Country foreign personnel who
are necessary for the execution of the Works to the extent allowed
by the applicable Laws, and shall ensure that these personnel are
provided with the required residence visas and work permits.  The
Employer will, if requested by the Contractor, use its best
endeavors in a timely and expeditious manner to assist in
obtaining any permission required for bringing in the
Contractor's personnel (GCC 9.4.3).

Each entry is one foreign person: why the person is necessary for
the execution of the Works and the applicable-law reference are
recorded as typed (no law is invented), the residence-visa and
work-permit states are chosen explicitly with no default, and
employer assistance is recorded only as requested/given facts.
Both issued is derived and named; whichever document is not
issued is named under GCC 9.4.3, and expiry is judged only at a
chosen as-of date.  A second standing entry for the same person
is refused so nobody is counted twice; renewal goes through
correction.  Correction and cancel/restore need a written reason
and history is preserved.
"""

from __future__ import annotations

from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import choice_field, date_field, reason_text, required_field, text_field
from .store_identity import identity_key
from .store_register import standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

DOCUMENT_STATES = {
    "issued": "Issued — صدرت",
    "applied": "Applied for — اتقدم عليها",
    "not_yet": "Not yet — لسه",
}

ASSISTANCE_STATES = {
    "not_requested": "Not requested — ما اتطلبتش",
    "requested": "Requested from the Employer — اتطلبت من صاحب العمل",
}

_DOCUMENTS = (
    ("visa", "residence visa"),
    ("permit", "work permit"),
)


_required = required_field


_optional = partial(text_field, required=False, length="name")


_reason = reason_text


_choice = partial(choice_field, style="dict_never_guessed")


_date = date_field


def _document(fields: dict[str, Any], prefix: str, label: str) -> dict[str, str]:
    state = _choice(fields, f"{prefix}_state", DOCUMENT_STATES)
    number = _optional(fields, f"{prefix}_number")
    issued = _date(fields, f"{prefix}_issued", required=False)
    expiry = _date(fields, f"{prefix}_expiry", required=False)
    applied = _date(fields, f"{prefix}_applied", required=False)
    if state == "issued":
        if not number or not issued or not expiry:
            raise ValueError(
                f"{prefix}_number, {prefix}_issued and {prefix}_expiry are "
                f"required for an issued {label} (GCC 9.4.3) — refused, "
                "nothing stored"
            )
        if applied:
            raise ValueError(f"{prefix}_applied {applied} named but the {label} is issued — refused, nothing stored")
        if date.fromisoformat(expiry) <= date.fromisoformat(issued):
            raise ValueError(
                f"{prefix}_expiry {expiry} is not after {prefix}_issued {issued} — refused, nothing stored"
            )
    elif state == "applied":
        if not applied:
            raise ValueError(f"{prefix}_applied is required when the {label} is applied for — refused, nothing stored")
        if number or issued or expiry:
            raise ValueError(
                f"{label} number/issued/expiry named but the {label} is only applied for — refused, nothing stored"
            )
    elif number or issued or expiry or applied:
        raise ValueError(f"{label} fields named but its state is not_yet — refused, nothing stored")
    return {
        f"{prefix}_state": state,
        f"{prefix}_number": number,
        f"{prefix}_issued": issued,
        f"{prefix}_expiry": expiry,
        f"{prefix}_applied": applied,
    }


def _assistance(fields: dict[str, Any]) -> dict[str, str]:
    state = _choice(fields, "assistance_state", ASSISTANCE_STATES)
    requested = _date(fields, "assistance_requested", required=False)
    given = _date(fields, "assistance_given", required=False)
    if state == "not_requested" and (requested or given):
        raise ValueError(
            "assistance dates named but assistance was not requested "
            "(GCC 9.4.3: the Employer assists if requested) — refused, "
            "nothing stored"
        )
    if state == "requested":
        if not requested:
            raise ValueError(
                "assistance_requested is required when Employer "
                "assistance was requested (GCC 9.4.3) — refused, "
                "nothing stored"
            )
        if given and date.fromisoformat(given) < date.fromisoformat(requested):
            raise ValueError(
                f"assistance_given {given} is before assistance_requested {requested} — refused, nothing stored"
            )
    return {
        "assistance_state": state,
        "assistance_requested": requested,
        "assistance_given": given,
    }


def _documents_and_assistance(fields: dict[str, Any]) -> dict[str, str]:
    values: dict[str, str] = {}
    for prefix, label in _DOCUMENTS:
        values.update(_document(fields, prefix, label))
    values.update(_assistance(fields))
    return values


def foreign_personnel_standing(row: dict[str, Any], as_of: str = "") -> str:
    """Named standing of one entry; expiry only at a chosen as-of."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    parts = []
    for prefix, label in _DOCUMENTS:
        state = row[f"{prefix}_state"]
        if state == "issued":
            part = f"{label} {row[f'{prefix}_number']} issued, expiry {row[f'{prefix}_expiry']}"
            if as_of and date.fromisoformat(as_of) > date.fromisoformat(row[f"{prefix}_expiry"]):
                part += f" — {label} expired {row[f'{prefix}_expiry']} at {as_of}"
            parts.append(part)
        elif state == "applied":
            parts.append(
                f"{label} not yet issued (applied {row[f'{prefix}_applied']}; "
                "GCC 9.4.3 requires the Contractor to ensure it is provided)"
            )
        else:
            parts.append(
                f"{label} not yet issued and not applied for "
                "(GCC 9.4.3 requires the Contractor to ensure it is provided)"
            )
    if row["visa_state"] == "issued" and row["permit_state"] == "issued":
        head = "residence visa and work permit in place"
    else:
        head = "documents incomplete under GCC 9.4.3"
    if row["assistance_state"] == "requested":
        help_text = f"Employer assistance requested {row['assistance_requested']}"
        help_text += f", given {row['assistance_given']}" if row["assistance_given"] else ", not yet given"
    else:
        help_text = "Employer assistance not requested"
    return f"{row['reference']} {row['person_name']}: {head}; " + "; ".join(parts) + f"; {help_text}"


def _list_foreign_personnel(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM foreign_personnel WHERE contract_id=? ORDER BY start_date, reference, id",
            (contract_id,),
        )
    ]


def _get_foreign_personnel(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM foreign_personnel WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_foreign_personnel(self, entry_id), "foreign personnel")


def _create_foreign_personnel(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        person_name = _required(fields, "person_name")
        home_country = _required(fields, "home_country")
        role = _required(fields, "role")
        necessity = _required(fields, "necessity")
        law_reference = _required(fields, "law_reference")
        start = _date(fields, "start_date")
        end = _date(fields, "end_date", required=False)
        if end and date.fromisoformat(end) < date.fromisoformat(start):
            raise ValueError(f"end_date {end} is before start_date {start} — refused, nothing stored")
        values = _documents_and_assistance(fields)
        for row in _list_foreign_personnel(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants "
                    "are one entry) — same reference twice refused, "
                    "nothing stored"
                )
            if row["status"] == "standing" and identity_key(row["person_name"]) == identity_key(person_name):
                raise ValueError(
                    f"{person_name} is already recorded standing as "
                    f"{row['reference']}; one person is never counted "
                    "twice — correct that entry instead, nothing stored"
                )
        columns = [
            "contract_id",
            "reference",
            "person_name",
            "home_country",
            "role",
            "necessity",
            "law_reference",
            "start_date",
            "end_date",
            *values.keys(),
            "history",
        ]
        history = (
            f"{person_name} ({home_country}) {role} from {start}; "
            f"visa {values['visa_state']}, permit {values['permit_state']}, "
            f"assistance {values['assistance_state']}"
        )
        cur = self.conn.execute(
            f"INSERT INTO foreign_personnel ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
            (
                contract_id,
                reference,
                person_name,
                home_country,
                role,
                necessity,
                law_reference,
                start,
                end,
                *values.values(),
                history,
            ),
        )
        self.conn.commit()
        return cur.lastrowid


def _correct_foreign_personnel(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        values = _documents_and_assistance(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"]
            + f"\ncorrected documents (was visa {row['visa_state']}"
            + (f" applied {row['visa_applied']}" if row["visa_applied"] else "")
            + f", permit {row['permit_state']}"
            + (f" applied {row['permit_applied']}" if row["permit_applied"] else "")
            + f", assistance {row['assistance_state']}): {reason}"
        ).strip()
        assignments = ", ".join(f"{name}=?" for name in values)
        self.conn.execute(
            f"UPDATE foreign_personnel SET {assignments}, history=? WHERE id=?",
            (*values.values(), history, entry_id),
        )
        self.conn.commit()


def _set_foreign_personnel_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_foreign_personnel(self, entry_id)
        if not row:
            raise ValueError("foreign personnel entry not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"entry {row['reference']} is {row['status']}; it cannot move to {status} from there — nothing changed"
            )
        if status == "standing":
            for other in _list_foreign_personnel(self, row["contract_id"]):
                if (
                    other["id"] != entry_id
                    and other["status"] == "standing"
                    and identity_key(other["person_name"]) == identity_key(row["person_name"])
                ):
                    raise ValueError(
                        f"{row['person_name']} is already recorded standing "
                        f"as {other['reference']}; restoring would count "
                        "one person twice — nothing changed"
                    )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "foreign_personnel", ("status", "history"), (status, history), entry_id)


def _foreign_personnel_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_foreign_personnel(self, contract_id) if r["status"] == "standing"]
    totals: dict[str, Any] = {
        "standing": len(rows),
        "both_in_place": sum(1 for r in rows if r["visa_state"] == "issued" and r["permit_state"] == "issued"),
        "assistance_requested": sum(1 for r in rows if r["assistance_state"] == "requested"),
    }
    for prefix, _label in _DOCUMENTS:
        for state in DOCUMENT_STATES:
            totals[f"{prefix}_{state}"] = sum(1 for r in rows if r[f"{prefix}_state"] == state)
    return totals
