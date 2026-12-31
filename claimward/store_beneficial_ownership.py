"""Beneficial ownership disclosure register (SPD Section X).

The Beneficial Ownership Disclosure Form is completed by
the successful Bidder, a separate Form for each joint
venture member, with information current as of the date
of submission.  A Beneficial Owner is any natural person
who ultimately owns or controls the Bidder by meeting one
or more of: directly or indirectly holding 25% or more
of the shares; directly or indirectly holding 25% or
more of the voting rights; directly or indirectly having
the right to appoint a majority of the board of directors
or equivalent governing body (Section X).

Each entry is one disclosure form: reference, bidder,
submission date, signer name/title and date signed are
recorded as typed.  The selected option is explicit,
never defaulted: owners_provided carries the owner
identity (full name, nationality, country of residence)
as typed and an explicit yes/no for each condition, at
least one yes; no_beneficial_owner carries the
declaration basis as typed and no owner fields, named no
beneficial owner against Section X; unable_to_identify
carries the explanation why as typed and no owner
fields.  Crossed fields are refused.  Correction and
cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, reason_text, required_field, text_field
from .store_register import (
    get_entry,
    insert_entry,
    list_entries,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
    update_metric_entry,
)

if TYPE_CHECKING:
    from .store import Store

_OPTIONS = ("owners_provided", "no_beneficial_owner", "unable_to_identify")
_YES_NO = ("yes", "no")
_CONDITIONS = ("shares_25", "voting_25", "board_appoint")


_required = required_field


_long = text_field


_reason = reason_text


_choice = partial(choice_field, style="tuple_or_assumed")


ENTRY_FIELDS = (
    "reference",
    "bidder",
    "submitted_on",
    "option",
    "owner_identity",
    "shares_25",
    "voting_25",
    "board_appoint",
    "declaration_basis",
    "unable_explanation",
    "signer_name",
    "signer_title",
    "date_signed",
)


def _metric(fields: dict[str, Any]) -> dict[str, Any]:
    bidder = _required(fields, "bidder")
    submitted_on = _required(fields, "submitted_on")
    option = _choice(fields, "option", _OPTIONS)
    owner_identity = str(fields.get("owner_identity") or "").strip()
    conditions = {name: str(fields.get(name) or "").strip() for name in _CONDITIONS}
    declaration_basis = str(fields.get("declaration_basis") or "").strip()
    unable_explanation = str(fields.get("unable_explanation") or "").strip()
    if option == "owners_provided":
        owner_identity = _long(fields, "owner_identity")
        conditions = {name: _choice(fields, name, _YES_NO) for name in _CONDITIONS}
        if "yes" not in conditions.values():
            raise ValueError(
                "owners_provided needs at least one Section X condition "
                "answered yes (25% shares, 25% voting rights, or board "
                "appointment right); name it no_beneficial_owner, or "
                "correct a condition — refused, nothing stored"
            )
        if declaration_basis or unable_explanation:
            raise ValueError(
                "option owners_provided carries no declaration_basis or "
                "unable_explanation text; clear the crossed text — "
                "refused, nothing stored"
            )
    else:
        if owner_identity or any(conditions.values()):
            raise ValueError(
                f"option {option} carries no owner_identity or condition "
                "answers; name it owners_provided, or clear the owner "
                "fields — refused, nothing stored"
            )
        if option == "no_beneficial_owner":
            declaration_basis = _long(fields, "declaration_basis")
            if unable_explanation:
                raise ValueError(
                    "option no_beneficial_owner carries no "
                    "unable_explanation text; name it unable_to_identify, "
                    "or clear the text — refused, nothing stored"
                )
        else:
            unable_explanation = _long(fields, "unable_explanation")
            if declaration_basis:
                raise ValueError(
                    "option unable_to_identify carries no declaration_basis "
                    "text; name it no_beneficial_owner, or clear the text — "
                    "refused, nothing stored"
                )
    return {
        "bidder": bidder,
        "submitted_on": submitted_on,
        "option": option,
        "owner_identity": owner_identity,
        **conditions,
        "declaration_basis": declaration_basis,
        "unable_explanation": unable_explanation,
        "signer_name": _required(fields, "signer_name"),
        "signer_title": _required(fields, "signer_title"),
        "date_signed": _required(fields, "date_signed"),
    }


def beneficial_ownership_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['submitted_on']}: {row['bidder']}"
    if row["option"] == "owners_provided":
        met = ", ".join(name for name in _CONDITIONS if row[name] == "yes")
        return (
            f"{head} — beneficial owner provided: {row['owner_identity']} "
            f"({met}) (Section X Beneficial Ownership Disclosure Form)"
        )
    if row["option"] == "no_beneficial_owner":
        return f"{head} — no beneficial owner against Section X: {row['declaration_basis']}"
    return f"{head} — unable to identify any beneficial owner (Section X): {row['unable_explanation']}"


def _list_beneficial_ownership(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "beneficial_ownership", contract_id, "reference")


def _get_beneficial_ownership(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "beneficial_ownership", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_beneficial_ownership(self, entry_id), "beneficial ownership")


_COLUMNS = (
    "bidder",
    "submitted_on",
    "option",
    "owner_identity",
    "shares_25",
    "voting_25",
    "board_appoint",
    "declaration_basis",
    "unable_explanation",
    "signer_name",
    "signer_title",
    "date_signed",
)


@archived_guard("contract", "create_beneficial_ownership")
def _create_beneficial_ownership(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        metric = _metric(fields)
        refuse_duplicate_reference(_list_beneficial_ownership(self, contract_id), reference)
        history = (
            f"bidder {metric['bidder']}; submitted {metric['submitted_on']}; "
            f"option {metric['option']}; signer {metric['signer_name']}"
        )
        return insert_entry(
            self.conn,
            "beneficial_ownership",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (contract_id, reference, *(metric[c] for c in _COLUMNS), history),
        )


@archived_guard("beneficial_ownership", "correct_beneficial_ownership")
def _correct_beneficial_ownership(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        metric = _metric(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected bidder {row['bidder']}->{metric['bidder']}, "
            f"option (was {row['option']})->{metric['option']}: {reason}"
        ).strip()
        update_metric_entry(self.conn, "beneficial_ownership", _COLUMNS, metric, history, entry_id)


@archived_guard("beneficial_ownership", "set_beneficial_ownership_status")
def _set_beneficial_ownership_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "beneficial_ownership",
            _get_beneficial_ownership(self, entry_id),
            status,
            reason,
            "beneficial ownership",
        )


def _beneficial_ownership_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_beneficial_ownership(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "owners_provided": sum(1 for r in rows if r["option"] == "owners_provided"),
        "no_beneficial_owner": sum(1 for r in rows if r["option"] == "no_beneficial_owner"),
        "unable_to_identify": sum(1 for r in rows if r["option"] == "unable_to_identify"),
    }
