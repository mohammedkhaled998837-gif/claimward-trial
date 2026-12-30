"""Work permits metric register (SPD Appendix B(d)(i)).

Progress reports include the status of all permits and
agreements: work permits — number required, number
received, actions taken for those not received
(Appendix B(d)(i)).

Each entry is one reporting period record: the reference
and reporting period are recorded as typed, the number
required and number received as typed whole numbers
(required at least 1, received between 0 and required;
received above required is refused named), and the
outstanding count is computed required minus received —
nothing is invented.  Actions state is chosen explicitly,
never defaulted: actions_taken carries the actions text
and only stands while permits are outstanding; not_yet
carries no text and is named actions for those not
received not yet recorded against Appendix B(d)(i), the
metric states no period and none is invented; all_received
carries no text and only stands when outstanding is 0,
named all required work permits received.  Correction of
the received count and actions state and cancel/restore
need a written reason and history is preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_fields import reason_text, required_field, whole_field
from .store_identity import reason_too_long
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

_STATES = ("actions_taken", "not_yet", "all_received")


_required = required_field


_reason = reason_text


_count = whole_field


ENTRY_FIELDS = (
    "reference",
    "reporting_period",
    "number_required",
    "number_received",
    "actions_state",
    "actions_taken",
)


def _counts(fields: dict[str, Any], required: int | None = None) -> tuple[int, int]:
    if required is None:
        required = _count(fields, "number_required")
        if required < 1:
            raise ValueError(
                f"number_required {required} is below 1; a work permits "
                "record names at least one required permit — refused, "
                "nothing stored"
            )
    received = _count(fields, "number_received")
    if received > required:
        raise ValueError(
            f"number_received {received} is above number_required "
            f"{required}; more work permits cannot be received than "
            "required (Appendix B(d)(i)) — refused, nothing stored"
        )
    return required, received


def _actions(fields: dict[str, Any], outstanding: int) -> tuple[str, str]:
    state = str(fields.get("actions_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"actions_state must be chosen explicitly as actions_taken, "
            f"not_yet or all_received (got {state!r}); the actions "
            "standing is never assumed — refused, nothing stored"
        )
    text = str(fields.get("actions_taken") or "").strip()
    if state == "all_received":
        if outstanding:
            raise ValueError(
                f"all_received cannot stand while {outstanding} work "
                "permits are not received; name actions_taken or "
                "not_yet (Appendix B(d)(i)) — refused, nothing stored"
            )
        if text:
            raise ValueError(
                "all_received carries no actions_taken text; clear it or name actions_taken — refused, nothing stored"
            )
        return state, ""
    if not outstanding:
        raise ValueError(
            f"{state} cannot stand when every required work permit "
            "is received; name all_received (Appendix B(d)(i)) — "
            "refused, nothing stored"
        )
    if state == "not_yet":
        if text:
            raise ValueError(
                "not_yet carries no actions_taken text; name it "
                "actions_taken or clear the text — refused, nothing stored"
            )
        return state, ""
    if not text:
        raise ValueError("actions_taken requires the actions text — refused, nothing stored")
    too_long = reason_too_long("actions_taken", text)
    if too_long:
        raise ValueError(too_long)
    return state, text


def work_permit_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    outstanding = row["number_required"] - row["number_received"]
    head = (
        f"{row['reference']} {row['reporting_period']}: "
        f"{row['number_received']} of {row['number_required']} "
        f"work permits received, {outstanding} not received"
    )
    if row["actions_state"] == "all_received":
        return f"{head} — all required work permits received (Appendix B(d)(i))"
    if row["actions_state"] == "actions_taken":
        return f"{head} — actions taken for those not received: {row['actions_taken']} (Appendix B(d)(i))"
    return f"{head} — actions taken for those not received not yet recorded against Appendix B(d)(i)"


def _list_work_permits(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM work_permits WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_work_permit(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM work_permits WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_work_permit(self, entry_id), "work permits")


def _create_work_permit(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        required, received = _counts(fields)
        state, text = _actions(fields, required - received)
        refuse_duplicate_reference(_list_work_permits(self, contract_id), reference)
        history = f"period {reporting_period}; required {required}; received {received}; actions {state}"
        return insert_entry(
            self.conn,
            "work_permits",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                reporting_period,
                required,
                received,
                state,
                text,
                history,
            ),
        )


def _correct_work_permit(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        required, received = _counts(fields, row["number_required"])
        state, text = _actions(fields, required - received)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected received {row['number_received']}->{received}, "
            f"actions (was {row['actions_state']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "work_permits",
            ("number_received", "actions_state", "actions_taken", "history"),
            (received, state, text, history),
            entry_id,
        )


def _set_work_permit_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "work_permits", _get_work_permit(self, entry_id), status, reason, "work permits")


def _work_permit_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_work_permits(self, contract_id) if r["status"] == "standing"]
    required = sum(r["number_required"] for r in rows)
    received = sum(r["number_received"] for r in rows)
    return {
        "standing": len(rows),
        "required": required,
        "received": received,
        "outstanding": required - received,
        "all_received": sum(1 for r in rows if r["actions_state"] == "all_received"),
        "actions_taken": sum(1 for r in rows if r["actions_state"] == "actions_taken"),
        "not_yet": sum(1 for r in rows if r["actions_state"] == "not_yet"),
    }
