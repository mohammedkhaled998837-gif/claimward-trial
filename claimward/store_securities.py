"""Performance security register (SPD GCC 54.1).

The Performance Security (and an environmental and social performance
security where the PCC specifies one) is provided to the Employer no
later than the date specified in the Letter of Acceptance, in the
amount specified in the PCC, issued by a bank or surety acceptable to
the Employer and denominated in the currencies in which the Contract
Price is payable.  A bank guarantee stays valid until 28 days from
the Certificate of Completion; a performance bond until one year
from it.

Each security is recorded exactly as issued — reference, kind and
form chosen explicitly (never defaulted), issuer, amount, currency
named explicitly, issue and expiry dates, the date provided and the
Letter of Acceptance deadline.  Provision after that deadline is a
recorded fact, shown named as late, never refused or hidden.  A
recorded security can be corrected, cancelled and restored from the
screen with a written reason; history is kept, so every step is
reversible.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import required_field
from .store_identity import field_date, identity_key, name_too_long, present, reason_too_long
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

SECURITY_KINDS = ("performance", "es_performance")
SECURITY_FORMS = ("bank_guarantee", "performance_bond", "other_named")


_required = partial(required_field, check_length=False)


ENTRY_FIELDS = (
    "reference",
    "kind",
    "form_kind",
    "issuer",
    "amount",
    "currency",
    "issue_date",
    "expiry_date",
    "provided_date",
    "loa_deadline_date",
)


def _amount(fields: dict[str, Any]) -> Decimal:
    raw = _required(fields, "amount")
    amount = parse_decimal(raw, "amount")
    if amount <= 0:
        raise ValueError(f"amount {amount} must be above zero — refused, nothing stored")
    return amount


def _list_securities(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM securities WHERE contract_id=? ORDER BY issue_date, id",
            (contract_id,),
        )
    ]


def _get_security(self: Store, security_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM securities WHERE id=?", (security_id,)).fetchone()
    return dict(row) if row else None


def _completion_certificate_date(self: Store, contract_id: int) -> str:
    """Certificate date on the certified final claim, or '' if none."""
    finals = [
        c
        for c in self.list_claims(contract_id)
        if c["is_final"] == 1 and c["status"] == "certified" and c.get("completion_certificate_date")
    ]
    return str(finals[-1]["completion_certificate_date"]) if finals else ""


def _security_required_valid_until(self: Store, contract_id: int, form_kind: str) -> str:
    """GCC 54.1 validity end from the completion certificate date.

    Bank guarantee: certificate + 28 days.  Performance bond:
    certificate + one calendar year (29 February lands on
    28 February).  Other named forms and a missing certificate date
    return '' — nothing is assumed.
    """
    cert_raw = self.completion_certificate_date(contract_id)
    if not cert_raw:
        return ""
    cert = date.fromisoformat(cert_raw)
    if form_kind == "bank_guarantee":
        return (cert + timedelta(days=28)).isoformat()
    if form_kind == "performance_bond":
        try:
            return cert.replace(year=cert.year + 1).isoformat()
        except ValueError:  # 29 February
            return cert.replace(year=cert.year + 1, day=28).isoformat()
    return ""


@archived_guard("contract", "create_security")
def _create_security(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        if not self.get_contract(contract_id):
            raise ValueError("contract not found — refused, nothing stored")
        reference = _required(fields, "reference")
        issuer = _required(fields, "issuer")
        currency = _required(fields, "currency")
        for label, value in (("security reference", reference), ("issuer", issuer), ("currency", currency)):
            too_long = name_too_long(label, value)
            if too_long:
                raise ValueError(too_long)
        kind = _required(fields, "kind")
        if kind not in SECURITY_KINDS:
            raise ValueError(
                f"kind {kind!r} is not one of {', '.join(SECURITY_KINDS)}"
                " — choose the security kind explicitly; refused, nothing stored"
            )
        form_kind = _required(fields, "form_kind")
        if form_kind not in SECURITY_FORMS:
            raise ValueError(
                f"form_kind {form_kind!r} is not one of {', '.join(SECURITY_FORMS)}"
                " — choose the security form explicitly; refused, nothing stored"
            )
        amount = _amount(fields)
        issue = field_date(fields, "issue_date", required=True)
        expiry = field_date(fields, "expiry_date", required=True)
        provided = field_date(fields, "provided_date", required=True)
        loa_deadline = field_date(fields, "loa_deadline_date", required=True)
        issue = present(issue, "issue")
        expiry = present(expiry, "expiry")
        provided = present(provided, "provided")
        loa_deadline = present(loa_deadline, "loa_deadline")
        if expiry < issue:
            raise ValueError(
                f"security {reference} expires {expiry.isoformat()} before it was"
                f" issued {issue.isoformat()} — refused, nothing stored"
            )
        dup = next(
            (s for s in self.list_securities(contract_id) if identity_key(s["reference"]) == identity_key(reference)),
            None,
        )
        if dup:
            raise ValueError(
                f"security {reference} is the same security as recorded"
                f" {dup['reference']} (case/space/invisible variants are one"
                " document) — same reference twice refused, nothing stored"
            )
        history = (
            f"recorded {kind} {form_kind} {amount} {currency} issued by {issuer}"
            f" {issue.isoformat()} to {expiry.isoformat()}, provided"
            f" {provided.isoformat()} (Letter of Acceptance deadline"
            f" {loa_deadline.isoformat()})"
        )
        return insert_entry(
            self.conn,
            "securities",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                form_kind,
                issuer,
                str(amount),
                currency,
                issue.isoformat(),
                expiry.isoformat(),
                provided.isoformat(),
                loa_deadline.isoformat(),
                history,
            ),
        )


@archived_guard("security", "correct_security")
def _correct_security(self: Store, security_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_security(security_id)
        if not row:
            raise ValueError("security not found — refused, nothing changed")
        issuer = _required(fields, "issuer")
        too_long = name_too_long("issuer", issuer)
        if too_long:
            raise ValueError(too_long)
        amount = _amount(fields)
        expiry = field_date(fields, "expiry_date", required=True)
        expiry = present(expiry, "expiry")
        if expiry.isoformat() < row["issue_date"]:
            raise ValueError(
                f"security {row['reference']} would expire {expiry.isoformat()}"
                f" before it was issued {row['issue_date']} — refused,"
                " nothing changed"
            )
        reason = _required(fields, "reason")
        too_long = reason_too_long("security correction reason", reason)
        if too_long:
            raise ValueError(too_long)
        history = (
            f"{row['history']}; corrected issuer {row['issuer']} -> {issuer},"
            f" amount {row['amount']} -> {amount}, expiry {row['expiry_date']}"
            f" -> {expiry.isoformat()}: {reason}"
        )
        update_entry(
            self.conn,
            "securities",
            ("issuer", "amount", "expiry_date", "history"),
            (issuer, str(amount), expiry.isoformat(), history),
            security_id,
        )


@archived_guard("security", "set_security_status")
def _set_security_status(self: Store, security_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = self.get_security(security_id)
        if not row:
            raise ValueError("security not found — refused, nothing changed")
        reason = str(reason or "").strip()
        if not reason:
            raise ValueError("a written reason is required to cancel or restore a security — refused, nothing changed")
        too_long = reason_too_long("security status reason", reason)
        if too_long:
            raise ValueError(too_long)
        if status == "cancelled" and row["status"] != "standing":
            raise ValueError(f"security {row['reference']} is already cancelled — refused, nothing changed")
        if status == "standing" and row["status"] != "cancelled":
            raise ValueError(f"security {row['reference']} already stands — refused, nothing changed")
        verb = "cancelled" if status == "cancelled" else "restored"
        history = f"{row['history']}; {verb}: {reason}"
        update_entry(self.conn, "securities", ("status", "history"), (status, history), security_id)
