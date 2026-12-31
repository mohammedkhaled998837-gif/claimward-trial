"""Non-discrimination and equal opportunity register (SPD GCC 9.4.18).

The Contractor shall not make decisions relating to the
employment or treatment of Contractor's Personnel on the basis
of personal characteristics unrelated to inherent job
requirements.  Employment is based on equal opportunity and
fair treatment, with no discrimination in recruitment and
hiring, compensation, working conditions and terms of
employment, access to training, job assignment, promotion,
termination of employment or retirement, or disciplinary
practices.  Special measures of protection or assistance to
remedy past discrimination or selection for a particular job
based on inherent requirements shall not be deemed
discrimination; protection and assistance are provided as
necessary including for women, people with disabilities,
migrant workers and children of working age (GCC 9.4.18).

Each entry is one employment or treatment decision check: the
aspect is chosen explicitly from the clause list with no
default, the personnel and the decision are recorded as
typed, and the basis is explicit.  A decision based on an
unrelated personal characteristic that proceeded is refused
naming GCC 9.4.18: record it as not proceeded, or as
discrimination found with its remedy state.  A discrimination
outcome on an inherent-requirement or special-measure basis
is refused, special measures being deemed not discrimination.
Correction of the outcome and cancel/restore need a written
reason and history is preserved.
"""

from __future__ import annotations

from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, reason_text, required_field, text_field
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

ASPECTS = {
    "recruitment_hiring": "Recruitment and hiring",
    "compensation": "Compensation incl. wages and benefits",
    "working_conditions": "Working conditions and terms",
    "training_access": "Access to training",
    "job_assignment": "Job assignment",
    "promotion": "Promotion",
    "termination_retirement": "Termination or retirement",
    "disciplinary": "Disciplinary practices",
}

BASES = {
    "inherent_requirement": "Inherent job requirement",
    "unrelated_characteristic": "Personal characteristic unrelated to the job",
    "special_measure": "Special measure of protection or assistance",
}

SPECIAL_GROUPS = {
    "women": "Women",
    "people_with_disabilities": "People with disabilities",
    "migrant_workers": "Migrant workers",
    "children_working_age": "Children of working age",
    "other_named": "Other group, named",
}

OUTCOMES = {
    "proceeded": "Decision proceeded",
    "not_proceeded": "Decision did not proceed",
    "discrimination_remedied": "Discrimination found, remedied",
    "discrimination_not_yet_remedied": "Discrimination found, not yet remedied",
}

_DISCRIMINATION = ("discrimination_remedied", "discrimination_not_yet_remedied")


_required = required_field


_optional = partial(text_field, required=False, length="name")


_reason = reason_text


_choice = partial(choice_field, style="dict_never_guessed")


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "personnel",
    "aspect",
    "decision",
    "decision_date",
    "basis",
    "basis_detail",
    "special_group",
    "special_group_detail",
    "outcome",
    "remedy_date",
    "remedy_action",
)


def _basis(fields: dict[str, Any]) -> tuple[str, str, str, str]:
    basis = _choice(fields, "basis", BASES)
    detail = _required(fields, "basis_detail")
    group = _optional(fields, "special_group")
    group_detail = _optional(fields, "special_group_detail")
    if basis == "special_measure":
        group = _choice(fields, "special_group", SPECIAL_GROUPS)
        if group == "other_named" and not group_detail:
            raise ValueError(
                "other_named special group needs special_group_detail naming the group — refused, nothing stored"
            )
        if group != "other_named" and group_detail:
            raise ValueError(
                "special_group_detail is only for other_named; the named groups carry none — refused, nothing stored"
            )
    elif group or group_detail:
        raise ValueError("special_group fields belong to a special_measure basis only — refused, nothing stored")
    return basis, detail, group, group_detail


def _outcome(fields: dict[str, Any], basis: str, decision_date: str) -> tuple[str, str, str]:
    outcome = _choice(fields, "outcome", OUTCOMES)
    remedy_date = _optional(fields, "remedy_date")
    remedy_action = _optional(fields, "remedy_action")
    if basis == "unrelated_characteristic" and outcome == "proceeded":
        raise ValueError(
            "a decision based on a personal characteristic unrelated "
            "to inherent job requirements shall not proceed "
            "(GCC 9.4.18); record not_proceeded, or discrimination "
            "found with its remedy state — refused, nothing stored"
        )
    if basis != "unrelated_characteristic" and outcome in _DISCRIMINATION:
        raise ValueError(
            "a discrimination outcome needs an unrelated_characteristic "
            "basis; inherent requirements and special measures are "
            "not deemed discrimination (GCC 9.4.18) — refused, "
            "nothing stored"
        )
    if outcome == "discrimination_remedied":
        if not remedy_date or not remedy_action:
            raise ValueError("remedied discrimination needs remedy_date and remedy_action — refused, nothing stored")
        remedy_date = parse_date(remedy_date, "remedy_date")
        if date.fromisoformat(remedy_date) < date.fromisoformat(decision_date):
            raise ValueError(
                f"remedy_date {remedy_date} is before decision_date {decision_date} — refused, nothing stored"
            )
    elif remedy_date or remedy_action:
        raise ValueError("only remedied discrimination carries remedy_date or remedy_action — refused, nothing stored")
    return outcome, remedy_date, remedy_action


def non_discrimination_standing(row: dict[str, Any]) -> str:
    """Named standing of one decision check; unremedied named."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    outcome = row["outcome"]
    if outcome == "discrimination_not_yet_remedied":
        named = "discrimination found, not yet remedied — against GCC 9.4.18"
    elif outcome == "discrimination_remedied":
        named = f"discrimination found, remedied {row['remedy_date']}"
    elif outcome == "proceeded":
        named = "decision proceeded"
    else:
        named = "decision did not proceed"
    return f"{row['reference']} {row['aspect']} for {row['personnel']} on {row['basis']} basis: {named} (GCC 9.4.18)"


def _list_non_discrimination(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "non_discrimination", contract_id, "decision_date, reference")


def _get_non_discrimination(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "non_discrimination", entry_id)


@archived_guard("contract", "create_non_discrimination")
def _create_non_discrimination(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        personnel = _required(fields, "personnel")
        aspect = _choice(fields, "aspect", ASPECTS)
        decision = _required(fields, "decision")
        decision_date = _date(fields, "decision_date")
        basis, detail, group, group_detail = _basis(fields)
        outcome, remedy_date, remedy_action = _outcome(fields, basis, decision_date)
        refuse_duplicate_reference(_list_non_discrimination(self, contract_id), reference)
        history = (
            f"{aspect} decision for {personnel} on {decision_date}: "
            f"{decision}; basis {basis}: {detail}"
            + (f" ({group} {group_detail})".rstrip() if group else "")
            + f"; outcome {outcome}"
            + (f" {remedy_date}: {remedy_action}" if outcome == "discrimination_remedied" else "")
        )
        return insert_entry(
            self.conn,
            "non_discrimination",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                personnel,
                aspect,
                decision,
                decision_date,
                basis,
                detail,
                group,
                group_detail,
                outcome,
                remedy_date,
                remedy_action,
                history,
            ),
        )


@archived_guard("non_discrimination", "correct_non_discrimination")
def _correct_non_discrimination(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_non_discrimination(self, entry_id), "non-discrimination")
        outcome, remedy_date, remedy_action = _outcome(fields, row["basis"], row["decision_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"]
            + f"\ncorrected outcome (was {row['outcome']}, now {outcome}"
            + (f" {remedy_date}: {remedy_action}" if outcome == "discrimination_remedied" else "")
            + f"): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "non_discrimination",
            ("outcome", "remedy_date", "remedy_action", "history"),
            (outcome, remedy_date, remedy_action, history),
            entry_id,
        )


@archived_guard("non_discrimination", "set_non_discrimination_status")
def _set_non_discrimination_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "non_discrimination",
            _get_non_discrimination(self, entry_id),
            status,
            reason,
            "non-discrimination",
        )


def _non_discrimination_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_non_discrimination(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "proceeded": sum(1 for r in rows if r["outcome"] == "proceeded"),
        "not_proceeded": sum(1 for r in rows if r["outcome"] == "not_proceeded"),
        "discrimination_found": sum(1 for r in rows if r["outcome"] in _DISCRIMINATION),
        "remedied": sum(1 for r in rows if r["outcome"] == "discrimination_remedied"),
        "not_yet_remedied": sum(1 for r in rows if r["outcome"] == "discrimination_not_yet_remedied"),
        "special_measures": sum(1 for r in rows if r["basis"] == "special_measure"),
        "inherent_requirement": sum(1 for r in rows if r["basis"] == "inherent_requirement"),
        "unrelated_characteristic": sum(1 for r in rows if r["basis"] == "unrelated_characteristic"),
    }
