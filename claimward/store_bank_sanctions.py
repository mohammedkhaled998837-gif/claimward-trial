"""Bank sanctions/ineligibility register (Appendix A 2.2(d)).

The Bank may sanction a firm or individual, indefinitely or
for a stated period, including publicly declaring ineligible
(i) to be awarded or otherwise benefit from a Bank-financed
contract, (ii) to be a nominated sub-contractor, consultant,
manufacturer or supplier, or service provider of an otherwise
eligible firm, and (iii) to receive loan proceeds or
otherwise participate in preparation or implementation of a
Bank-financed project (Appendix A 2.2(d)).  Practices are
defined in Appendix A 2.2(a): corrupt, fraudulent,
collusive, coercive and obstructive.

Each entry is one sanction declaration: the reference,
declared-on date and party name as typed.  Party kind,
practice, period kind and scope are chosen explicitly,
never defaulted.  A stated period carries the period as
typed and is named against Appendix A 2.2(d); an indefinite
sanction carries no period text.  Cross-state fields are
refused.  Correction and cancel/restore need a written
reason and history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field, text_field
from .store_register import (
    get_entry,
    insert_entry,
    list_entries,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
    update_entry,
)

if TYPE_CHECKING:
    from .store import Store

_PARTY_KINDS = ("firm", "individual")
_PRACTICES = ("corrupt", "fraudulent", "collusive", "coercive", "obstructive")
_PERIOD_KINDS = ("indefinite", "stated")
_SCOPES = ("award_benefit", "nominated_role", "loan_proceeds_participation")


_required = required_field


_optional = partial(text_field, required=False)


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "declared_on",
    "party_name",
    "party_kind",
    "practice",
    "period_kind",
    "stated_period",
    "scope",
)


def _choice(fields: dict[str, Any], name: str, allowed: tuple[str, ...], clause: str) -> str:
    value = str(fields.get(name) or "").strip()
    if value not in allowed:
        raise ValueError(
            f"{name} must be chosen explicitly as {' / '.join(allowed)} "
            f"(got {value!r}) ({clause}) — refused, nothing stored"
        )
    return value


def _sanction(fields: dict[str, Any]) -> tuple[str, str, str, str, str, str]:
    party_name = _required(fields, "party_name")
    party_kind = _choice(fields, "party_kind", _PARTY_KINDS, "Appendix A 2.2(d)")
    practice = _choice(fields, "practice", _PRACTICES, "Appendix A 2.2(a)")
    period_kind = _choice(fields, "period_kind", _PERIOD_KINDS, "Appendix A 2.2(d)")
    scope = _choice(fields, "scope", _SCOPES, "Appendix A 2.2(d)")
    stated_period = _optional(fields, "stated_period")
    if period_kind == "stated" and not stated_period:
        raise ValueError(
            "stated_period is required when the sanction is for a "
            "stated period (Appendix A 2.2(d)) — refused, nothing stored"
        )
    if period_kind == "indefinite" and stated_period:
        raise ValueError(
            "stated_period must be empty when the sanction is indefinite (Appendix A 2.2(d)) — refused, nothing stored"
        )
    return party_name, party_kind, practice, period_kind, stated_period, scope


def bank_sanction_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    period = "indefinite" if row["period_kind"] == "indefinite" else f"stated period {row['stated_period']}"
    return (
        f"{row['reference']} {row['declared_on']} — {row['party_kind']} {row['party_name']} "
        f"sanctioned for {row['practice']} practice, {period}, "
        f"ineligible: {row['scope']} (Appendix A 2.2(d))"
    )


def _list_bank_sanctions(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "bank_sanctions", contract_id, "reference")


def _get_bank_sanction(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "bank_sanctions", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_bank_sanction(self, entry_id), "bank sanction")


@archived_guard("contract", "create_bank_sanction")
def _create_bank_sanction(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        declared_on = _required(fields, "declared_on")
        party_name, party_kind, practice, period_kind, stated_period, scope = _sanction(fields)
        refuse_duplicate_reference(_list_bank_sanctions(self, contract_id), reference)
        history = f"declared {declared_on}; period {period_kind}; scope {scope}"
        return insert_entry(
            self.conn,
            "bank_sanctions",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                declared_on,
                party_name,
                party_kind,
                practice,
                period_kind,
                stated_period,
                scope,
                history,
            ),
        )


@archived_guard("bank_sanctions", "correct_bank_sanction")
def _correct_bank_sanction(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        party_name, party_kind, practice, period_kind, stated_period, scope = _sanction(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected sanction (was period {row['period_kind']}): {reason}").strip()
        update_entry(
            self.conn,
            "bank_sanctions",
            ("party_name", "party_kind", "practice", "period_kind", "stated_period", "scope", "history"),
            (party_name, party_kind, practice, period_kind, stated_period, scope, history),
            entry_id,
        )


@archived_guard("bank_sanctions", "set_bank_sanction_status")
def _set_bank_sanction_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "bank_sanctions", _get_bank_sanction(self, entry_id), status, reason, "bank sanction"
        )


def _bank_sanctions_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_bank_sanctions(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "indefinite": sum(1 for r in rows if r["period_kind"] == "indefinite"),
        "stated": sum(1 for r in rows if r["period_kind"] == "stated"),
    }
