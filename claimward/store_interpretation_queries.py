"""Interpretation queries register (SPD GCC 2.1).

In interpreting these GCC, words indicating one gender include
all genders; words indicating the singular also include the
plural and words indicating the plural also include the
singular; headings have no significance; words have their
normal meaning under the language of the Contract unless
specifically defined; and the Project Manager shall provide
instructions clarifying queries about these GCC (GCC 2.1).

Each entry is one query about these GCC put to the Project
Manager.  The clause or word in question, the query text and
who asked are recorded as typed.  The interpretation basis is
chosen explicitly from the clause's own rules, never
defaulted.  Instruction state is chosen explicitly:
instructed carries the instruction date (not before the query
date), the instruction text and its reference as typed; not
yet instructed carries none of those fields and is named
awaiting the Project Manager's clarifying instruction, with
no interval invented.  Correction of the instruction state
and cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import choice_field, date_field, reason_text, required_field
from .store_identity import name_too_long
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

BASES = {
    "gender": "words indicating one gender include all genders — صيغة جنس تشمل كل الأجناس",
    "singular_plural": "singular includes plural and plural includes singular — المفرد يشمل الجمع والعكس",
    "heading": "headings have no significance — العناوين مالها دلالة",
    "normal_meaning": "normal meaning under the language of the Contract — المعنى العادي بلغة العقد",
    "defined_term": "specifically defined term — مصطلح معرّف صراحة",
}


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")


_choice = partial(choice_field, style="dict_never_guessed")


ENTRY_FIELDS = (
    "reference",
    "subject",
    "basis",
    "query_text",
    "asked_by",
    "query_date",
    "instruction_state",
    "instruction_date",
    "instruction_text",
    "instruction_reference",
)


def _instruction(fields: dict[str, Any], query_date: str) -> tuple[str, str, str, str]:
    state = str(fields.get("instruction_state") or "").strip()
    if state not in ("instructed", "not_yet"):
        raise ValueError(
            f"instruction_state must be chosen explicitly as instructed or "
            f"not_yet (got {state!r}); an instruction is never assumed — "
            "refused, nothing stored"
        )
    instruction_date = _date(fields, "instruction_date", required=False)
    text = str(fields.get("instruction_text") or "").strip()
    reference = str(fields.get("instruction_reference") or "").strip()
    if state == "instructed" and (not instruction_date or not text or not reference):
        raise ValueError(
            "instructed requires instruction_date, instruction_text and "
            "instruction_reference together — refused, nothing stored"
        )
    if state == "not_yet" and (instruction_date or text or reference):
        raise ValueError(
            "not yet instructed carries no instruction_date, "
            "instruction_text or instruction_reference; name it "
            "instructed or clear all three — refused, nothing stored"
        )
    if instruction_date and instruction_date < query_date:
        raise ValueError(
            f"instruction_date {instruction_date} is before query_date {query_date} — refused, nothing stored"
        )
    for name, value in (("instruction_text", text), ("instruction_reference", reference)):
        too_long = name_too_long(name, value) if value else None
        if too_long:
            raise ValueError(too_long)
    return state, instruction_date, text, reference


def interpretation_queries_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["instruction_state"] == "instructed":
        part = (
            f"Project Manager instructed {row['instruction_date']} "
            f"({row['instruction_reference']}): {row['instruction_text']}"
        )
    else:
        part = (
            f"not yet instructed since {row['query_date']} — awaiting the "
            "Project Manager's clarifying instruction under GCC 2.1, "
            "and no interval is invented"
        )
    return (
        f"{row['reference']} {row['subject']} ({row['basis']}, asked by "
        f"{row['asked_by']} {row['query_date']}): {row['query_text']}; {part}"
    )


def _list_interpretation_queries(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM interpretation_queries WHERE contract_id=? ORDER BY query_date, reference, id",
            (contract_id,),
        )
    ]


def _get_interpretation_queries(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM interpretation_queries WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_interpretation_queries(self, entry_id), "interpretation query")


def _create_interpretation_queries(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        subject = _required(fields, "subject")
        basis = _choice(fields, "basis", BASES)
        query_text = _required(fields, "query_text")
        asked_by = _required(fields, "asked_by")
        query_date = _date(fields, "query_date", required=True)
        instruction_state, instruction_date, instruction_text, instruction_reference = _instruction(fields, query_date)
        refuse_duplicate_reference(_list_interpretation_queries(self, contract_id), reference)
        history = f"{subject} ({basis}) asked by {asked_by} {query_date}: {query_text}; instruction {instruction_state}"
        return insert_entry(
            self.conn,
            "interpretation_queries",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                subject,
                basis,
                query_text,
                asked_by,
                query_date,
                instruction_state,
                instruction_date,
                instruction_text,
                instruction_reference,
                history,
            ),
        )


def _correct_interpretation_queries(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        instruction_state, instruction_date, instruction_text, instruction_reference = _instruction(
            fields, row["query_date"]
        )
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected instruction (was {row['instruction_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "interpretation_queries",
            ("instruction_state", "instruction_date", "instruction_text", "instruction_reference", "history"),
            (instruction_state, instruction_date, instruction_text, instruction_reference, history),
            entry_id,
        )


def _set_interpretation_queries_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "interpretation_queries",
            _get_interpretation_queries(self, entry_id),
            status,
            reason,
            "interpretation query",
        )


def _interpretation_queries_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_interpretation_queries(self, contract_id) if r["status"] == "standing"]
    totals: dict[str, Any] = {
        "standing": len(rows),
        "instructed": sum(1 for r in rows if r["instruction_state"] == "instructed"),
        "not_yet": sum(1 for r in rows if r["instruction_state"] == "not_yet"),
    }
    for basis in BASES:
        totals[basis] = sum(1 for r in rows if r["basis"] == basis)
    return totals
