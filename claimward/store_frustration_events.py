"""Release from performance register (SPD GCC 64.1).

If the Contract is frustrated by the outbreak of war or by
any other event entirely outside the control of either the
Employer or the Contractor, the Project Manager shall
certify that the Contract has been frustrated.  The
Contractor shall make the Site safe and stop work as
quickly as possible after receiving this certificate and
shall be paid for all work carried out before receiving it
and for any work carried out afterwards to which a
commitment was made (GCC 64.1).

The event kind is chosen explicitly, never defaulted.
"As quickly as possible" carries no source number, so the
days between the certificate and making the Site safe /
stopping work are shown and no limit is invented.  Money
is Decimal in a named currency; currencies are never
mixed in totals.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import date_field, optional_date_field, reason_text, required_field, text_field
from .store_identity import identity_key
from .store_register import insert_entry, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

EVENT_KINDS: dict[str, str] = {
    "war_outbreak": "outbreak of war (GCC 64.1)",
    "other_outside_control": ("other event entirely outside the control of either party (GCC 64.1)"),
}


_required = required_field


_optional = partial(text_field, required=False, length="name")


_reason = reason_text


_date = date_field


_optional_date = optional_date_field


ENTRY_FIELDS = (
    "reference",
    "event_kind",
    "event_date",
    "certificate_reference",
    "certificate_date",
    "site_safe_date",
    "work_stopped_date",
    "currency",
    "work_before_certificate",
    "committed_work_after",
    "committed_work_description",
    "description",
)


def _money(fields: dict[str, Any], name: str) -> Decimal:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required — refused, nothing stored")
    amount = parse_decimal(raw, name)
    if amount < 0:
        raise ValueError(f"{name} is negative; a payable value cannot be below zero — refused, nothing stored")
    return amount


def payable_total(row: dict[str, Any]) -> Decimal:
    """Work before the certificate plus committed work after it."""
    return Decimal(row["work_before_certificate"]) + Decimal(row["committed_work_after"])


def frustration_standing(row: dict[str, Any], as_of: str | None) -> str:
    """Named standing of one event; waiting judged only at as_of."""
    if not row["certificate_date"]:
        if as_of:
            waited = (date.fromisoformat(as_of) - date.fromisoformat(row["event_date"])).days
            return f"awaiting the Project Manager certificate (GCC 64.1); {waited} day(s) since the event at {as_of}"
        return "awaiting the Project Manager certificate (GCC 64.1); no as_of chosen, no waiting judgement"
    certificate = date.fromisoformat(row["certificate_date"])
    parts = [f"certified frustrated by the Project Manager on {row['certificate_date']} (GCC 64.1)"]
    if row["site_safe_date"]:
        days = (date.fromisoformat(row["site_safe_date"]) - certificate).days
        parts.append(f"Site made safe {row['site_safe_date']}, {days} day(s) after the certificate")
    else:
        parts.append("Site not yet recorded made safe")
    if row["work_stopped_date"]:
        days = (date.fromisoformat(row["work_stopped_date"]) - certificate).days
        parts.append(f"work stopped {row['work_stopped_date']}, {days} day(s) after the certificate")
    else:
        parts.append("work not yet recorded stopped")
    parts.append(
        f"payable {payable_total(row)} {row['currency']} for work before receiving "
        "the certificate plus committed work afterwards (GCC 64.1)"
    )
    return "; ".join(parts)


def _list_frustration_events(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM frustration_events WHERE contract_id=? ORDER BY id",
            (contract_id,),
        )
    ]


def _get_frustration_event(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM frustration_events WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_frustration_event(self, entry_id), "frustration event")


@archived_guard("contract", "create_frustration_event")
def _create_frustration_event(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        event_kind = str(fields.get("event_kind") or "").strip()
        if event_kind not in EVENT_KINDS:
            raise ValueError(
                f"event_kind must be chosen explicitly as one of {sorted(EVENT_KINDS)} "
                f"(got {event_kind!r}) — refused, nothing stored"
            )
        event_date = _date(fields, "event_date")
        certificate_reference = _optional(fields, "certificate_reference")
        certificate_date = _optional_date(fields, "certificate_date")
        if bool(certificate_reference) != bool(certificate_date):
            raise ValueError(
                "certificate_reference and certificate_date are recorded together; "
                "the Project Manager certificate (GCC 64.1) needs both or neither "
                "— refused, nothing stored"
            )
        if certificate_date and certificate_date < event_date:
            raise ValueError(
                f"certificate_date {certificate_date} is before event_date {event_date}; "
                "the GCC 64.1 certificate certifies a frustration that has happened "
                "— refused, nothing stored"
            )
        site_safe_date = _optional_date(fields, "site_safe_date")
        work_stopped_date = _optional_date(fields, "work_stopped_date")
        for name, value in (("site_safe_date", site_safe_date), ("work_stopped_date", work_stopped_date)):
            if value and not certificate_date:
                raise ValueError(
                    f"{name} {value} is recorded without a Project Manager certificate; "
                    "GCC 64.1 makes the Site safe and stops work after receiving the "
                    "certificate — refused, nothing stored"
                )
            if value and certificate_date and value < certificate_date:
                raise ValueError(
                    f"{name} {value} is before certificate_date {certificate_date}; "
                    "GCC 64.1 acts after receiving the certificate — refused, nothing stored"
                )
        currency = _required(fields, "currency")
        work_before = _money(fields, "work_before_certificate")
        committed_after = _money(fields, "committed_work_after")
        if not certificate_date and (work_before > 0 or committed_after > 0):
            raise ValueError(
                "a payable amount is recorded without a Project Manager certificate; "
                "GCC 64.1 pays for work before receiving the certificate and committed "
                "work afterwards — refused, nothing stored"
            )
        committed_description = _optional(fields, "committed_work_description")
        if committed_after > 0 and not committed_description:
            raise ValueError(
                "committed_work_description is required when committed_work_after is "
                "positive; the commitment made must be named (GCC 64.1) — refused, nothing stored"
            )
        if committed_after == 0 and committed_description:
            raise ValueError(
                "committed_work_description names a commitment but committed_work_after "
                "is zero — refused, nothing stored"
            )
        description = _required(fields, "description")
        for row in _list_frustration_events(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "frustration_events",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                event_kind,
                event_date,
                certificate_reference or None,
                certificate_date,
                site_safe_date,
                work_stopped_date,
                currency,
                str(work_before),
                str(committed_after),
                committed_description,
                description,
                f"{event_kind} event {event_date}: {description}",
            ),
        )


@archived_guard("frustration_event", "correct_frustration_event")
def _correct_frustration_event(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        description = _required(fields, "description")
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected description (was {row['description']}): {reason}").strip()
        update_entry(self.conn, "frustration_events", ("description", "history"), (description, history), entry_id)


@archived_guard("frustration_event", "set_frustration_event_status")
def _set_frustration_event_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "frustration_events", _get_frustration_event(self, entry_id), status, reason, "frustration event"
        )


def _frustration_event_totals(self: Store, contract_id: int, as_of: str | None = None) -> dict[str, Any]:
    per_kind = {kind: 0 for kind in EVENT_KINDS}
    by_currency: dict[str, Decimal] = {}
    standing = 0
    certified = 0
    site_made_safe = 0
    work_stopped = 0
    for row in _list_frustration_events(self, contract_id):
        if row["status"] != "standing":
            continue
        standing += 1
        per_kind[row["event_kind"]] += 1
        if row["certificate_date"]:
            certified += 1
        if row["site_safe_date"]:
            site_made_safe += 1
        if row["work_stopped_date"]:
            work_stopped += 1
        by_currency[row["currency"]] = by_currency.get(row["currency"], Decimal("0")) + payable_total(row)
    return {
        "standing": standing,
        "per_kind": per_kind,
        "certified": certified,
        "awaiting_certificate": standing - certified,
        "site_made_safe": site_made_safe,
        "work_stopped": work_stopped,
        "by_currency": by_currency,
        "as_of": as_of,
    }
