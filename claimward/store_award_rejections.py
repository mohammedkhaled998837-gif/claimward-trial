"""Award rejection register (SPD Appendix A 2.2(b)).

The Bank rejects a proposal for award if it determines
that the firm or individual recommended for award, any of
its personnel, or its agents, or its sub-consultants,
sub-contractors, service providers, suppliers and/or
their employees, has, directly or indirectly, engaged in
corrupt, fraudulent, collusive, coercive, or obstructive
practices in competing for the contract in question
(Appendix A 2.2(b); practices defined in 2.2(a)).

Each entry is one Bank determination on a recommended
award: the reference, recommended party and determination
date are recorded as typed.  Practice, actor kind and
engagement are explicit, never defaulted.  Outcome is
explicit: rejected carries the rejection details as typed
and no basis text; not_rejected carries the basis as
typed, no rejection details, and is named not rejected
against Appendix A 2.2(b).  Correction and cancel/restore
need a written reason and history is preserved.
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

_PRACTICES = ("corrupt", "fraudulent", "collusive", "coercive", "obstructive")
_ACTORS = (
    "firm",
    "personnel",
    "agent",
    "sub_consultant",
    "sub_contractor",
    "service_provider",
    "supplier",
    "employee",
)
_ENGAGEMENTS = ("direct", "indirect")
_OUTCOMES = ("rejected", "not_rejected")


_required = required_field


_long = text_field


_reason = reason_text


_choice = partial(choice_field, style="tuple_or_assumed")


ENTRY_FIELDS = (
    "reference",
    "recommended_party",
    "determination_date",
    "practice",
    "actor_kind",
    "engagement",
    "outcome",
    "rejection_details",
    "not_rejected_basis",
)


def _metric(fields: dict[str, Any]) -> dict[str, Any]:
    recommended_party = _required(fields, "recommended_party")
    determination_date = _required(fields, "determination_date")
    practice = _choice(fields, "practice", _PRACTICES)
    actor_kind = _choice(fields, "actor_kind", _ACTORS)
    engagement = _choice(fields, "engagement", _ENGAGEMENTS)
    outcome = _choice(fields, "outcome", _OUTCOMES)
    rejection_details = str(fields.get("rejection_details") or "").strip()
    not_rejected_basis = str(fields.get("not_rejected_basis") or "").strip()
    if outcome == "rejected":
        rejection_details = _long(fields, "rejection_details")
        if not_rejected_basis:
            raise ValueError(
                "outcome rejected carries no not_rejected_basis "
                "text; name it not_rejected, or clear the text — "
                "refused, nothing stored"
            )
    else:
        not_rejected_basis = _long(fields, "not_rejected_basis")
        if rejection_details:
            raise ValueError(
                "outcome not_rejected carries no rejection_details "
                "text; name it rejected, or clear the text — "
                "refused, nothing stored"
            )
    return {
        "recommended_party": recommended_party,
        "determination_date": determination_date,
        "practice": practice,
        "actor_kind": actor_kind,
        "engagement": engagement,
        "outcome": outcome,
        "rejection_details": rejection_details,
        "not_rejected_basis": not_rejected_basis,
    }


def award_rejections_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = (
        f"{row['reference']} {row['determination_date']}: "
        f"{row['recommended_party']}, {row['engagement']} "
        f"{row['practice']} practice by {row['actor_kind']}"
    )
    if row["outcome"] == "rejected":
        return f"{head} — proposal for award rejected: {row['rejection_details']} (Appendix A 2.2(b))"
    return f"{head} — not rejected against Appendix A 2.2(b): {row['not_rejected_basis']}"


def _list_award_rejections(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "award_rejections", contract_id, "reference")


def _get_award_rejections(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "award_rejections", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_award_rejections(self, entry_id), "award rejection")


_COLUMNS = (
    "recommended_party",
    "determination_date",
    "practice",
    "actor_kind",
    "engagement",
    "outcome",
    "rejection_details",
    "not_rejected_basis",
)


@archived_guard("contract", "create_award_rejections")
def _create_award_rejections(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        metric = _metric(fields)
        refuse_duplicate_reference(_list_award_rejections(self, contract_id), reference)
        history = (
            f"party {metric['recommended_party']}; date {metric['determination_date']}; "
            f"practice {metric['practice']}; actor {metric['actor_kind']}; "
            f"engagement {metric['engagement']}; outcome {metric['outcome']}"
        )
        return insert_entry(
            self.conn,
            "award_rejections",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (contract_id, reference, *(metric[c] for c in _COLUMNS), history),
        )


@archived_guard("award_rejections", "correct_award_rejections")
def _correct_award_rejections(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        metric = _metric(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected party {row['recommended_party']}->{metric['recommended_party']}, "
            f"practice {row['practice']}->{metric['practice']}, "
            f"outcome (was {row['outcome']})->{metric['outcome']}: {reason}"
        ).strip()
        update_metric_entry(self.conn, "award_rejections", _COLUMNS, metric, history, entry_id)


@archived_guard("award_rejections", "set_award_rejections_status")
def _set_award_rejections_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "award_rejections", _get_award_rejections(self, entry_id), status, reason, "award rejection"
        )


def _award_rejections_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_award_rejections(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "rejected": sum(1 for r in rows if r["outcome"] == "rejected"),
        "not_rejected": sum(1 for r in rows if r["outcome"] == "not_rejected"),
    }
