"""Misprocurement declaration register (Appendix A 2.2(c)).

In addition to the legal remedies in the Legal Agreement,
the Bank may take other appropriate actions, including
declaring misprocurement, if it determines at any time
that representatives of the Borrower or of a recipient of
any part of the proceeds of the loan engaged in corrupt,
fraudulent, collusive, coercive, or obstructive practices
during the procurement process, selection and/or execution
of the contract in question, without the Borrower having
taken timely and appropriate action satisfactory to the
Bank to address such practices when they occur, including
by failing to inform the Bank in a timely manner at the
time they knew of the practices (Appendix A 2.2(c);
practices defined in 2.2(a)).

Each entry is one Bank determination: the reference,
determination date and representative are recorded as
typed and nothing is invented.  Representative of, practice,
phase, borrower action and outcome are chosen explicitly,
never defaulted.  Timely and appropriate action is recorded
with its details as typed; action not taken with the failure
details as typed.  Misprocurement declared is recorded with
the Bank action as typed and only where borrower action was
not taken; not declared with the basis as typed.  Fields of
the other choice are refused.  Correction and cancel/restore
need a written reason and history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import blank_field, choice_field, reason_text, required_field, text_field
from .store_register import refuse_duplicate_reference, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

_CLAUSE = "Appendix A 2.2(c)"
_OF = ("borrower", "proceeds_recipient")
_PRACTICES = ("corrupt", "fraudulent", "collusive", "coercive", "obstructive")
_PHASES = ("procurement", "selection", "execution")
_ACTIONS = ("timely_appropriate", "not_taken")
_OUTCOMES = ("declared", "not_declared")


_required = required_field


_text = text_field


_blank = partial(blank_field, note=f"for this choice ({_CLAUSE})")


_choice = partial(choice_field, style="tuple_or_note", note=_CLAUSE)


_reason = reason_text


def _entry(fields: dict[str, Any]) -> tuple[str, ...]:
    determined_on = _required(fields, "determined_on")
    representative = _required(fields, "representative")
    representative_of = _choice(fields, "representative_of", _OF)
    practice = _choice(fields, "practice", _PRACTICES)
    phase = _choice(fields, "phase", _PHASES)
    borrower_action = _choice(fields, "borrower_action", _ACTIONS)
    if borrower_action == "timely_appropriate":
        action_details = _text(fields, "action_details")
        failure_details = _blank(fields, "failure_details")
    else:
        action_details = _blank(fields, "action_details")
        failure_details = _text(fields, "failure_details")
    outcome = _choice(fields, "outcome", _OUTCOMES)
    if outcome == "declared":
        if borrower_action != "not_taken":
            raise ValueError(
                "misprocurement declared needs borrower action not taken: "
                "the Bank may declare misprocurement where the Borrower has "
                "not taken timely and appropriate action satisfactory to "
                f"the Bank ({_CLAUSE}) — refused, nothing stored"
            )
        bank_action = _text(fields, "bank_action")
        basis = _blank(fields, "basis")
    else:
        bank_action = _blank(fields, "bank_action")
        basis = _text(fields, "basis")
    return (
        determined_on,
        representative,
        representative_of,
        practice,
        phase,
        borrower_action,
        action_details,
        failure_details,
        outcome,
        bank_action,
        basis,
    )


def misprocurement_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['determined_on']}"
    who = (
        f"{row['representative']} (representative of {row['representative_of']}), "
        f"{row['practice']} practice during {row['phase']}"
    )
    if row["outcome"] == "declared":
        return (
            f"{head} — {who}; borrower action not taken: "
            f"{row['failure_details']}; misprocurement declared: "
            f"{row['bank_action']} ({_CLAUSE})"
        )
    return (
        f"{head} — {who}; borrower action {row['borrower_action']}; "
        f"misprocurement not declared: {row['basis']} ({_CLAUSE})"
    )


def _list_misprocurement(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM misprocurement WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_misprocurement(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM misprocurement WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_misprocurement(self, entry_id), "misprocurement")


_COLUMNS = (
    "determined_on, representative, representative_of, practice, phase, "
    "borrower_action, action_details, failure_details, outcome, "
    "bank_action, basis"
)


def _create_misprocurement(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        values = _entry(fields)
        refuse_duplicate_reference(_list_misprocurement(self, contract_id), reference)
        history = f"outcome {values[8]}"
        cur = self.conn.execute(
            f"INSERT INTO misprocurement (contract_id, reference, {_COLUMNS}, history) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (contract_id, reference, *values, history),
        )
        self.conn.commit()
        return cur.lastrowid


def _correct_misprocurement(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        values = _entry(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected misprocurement (was outcome {row['outcome']}): {reason}").strip()
        assignments = ", ".join(f"{c.strip()}=?" for c in _COLUMNS.split(","))
        self.conn.execute(
            f"UPDATE misprocurement SET {assignments}, history=? WHERE id=?",
            (*values, history, entry_id),
        )
        self.conn.commit()


def _set_misprocurement_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "misprocurement", _get_misprocurement(self, entry_id), status, reason, "misprocurement"
        )


def _misprocurement_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_misprocurement(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "declared": sum(1 for r in rows if r["outcome"] == "declared"),
        "not_declared": sum(1 for r in rows if r["outcome"] == "not_declared"),
    }
