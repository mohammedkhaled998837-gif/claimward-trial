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
from .store_fields import choice_field, date_field, reason_text, required_field, text_field
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

ASPECTS = {
    "recruitment_hiring": "Recruitment and hiring — التوظيف والتعيين",
    "compensation": "Compensation incl. wages and benefits — الأجر والمزايا",
    "working_conditions": "Working conditions and terms — ظروف وشروط الشغل",
    "training_access": "Access to training — الوصول للتدريب",
    "job_assignment": "Job assignment — إسناد الشغل",
    "promotion": "Promotion — الترقية",
    "termination_retirement": "Termination or retirement — إنهاء الخدمة أو التقاعد",
    "disciplinary": "Disciplinary practices — الإجراءات التأديبية",
}

BASES = {
    "inherent_requirement": "Inherent job requirement — متطلب أصيل في الشغل",
    "unrelated_characteristic": "Personal characteristic unrelated to the job — صفة شخصية لا علاقة لها بالشغل",
    "special_measure": "Special measure of protection or assistance — إجراء خاص للحماية أو المساعدة",
}

SPECIAL_GROUPS = {
    "women": "Women — النساء",
    "people_with_disabilities": "People with disabilities — ذوو الإعاقة",
    "migrant_workers": "Migrant workers — العمال المهاجرون",
    "children_working_age": "Children of working age — الأطفال في سن الشغل",
    "other_named": "Other group, named — مجموعة تانية مسماة",
}

OUTCOMES = {
    "proceeded": "Decision proceeded — القرار مضى",
    "not_proceeded": "Decision did not proceed — القرار ما مضاش",
    "discrimination_remedied": "Discrimination found, remedied — تمييز اتلقى واتصلّح",
    "discrimination_not_yet_remedied": "Discrimination found, not yet remedied — تمييز اتلقى ولسه ما اتصلّحش",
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
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM non_discrimination WHERE contract_id=? ORDER BY decision_date, reference, id",
            (contract_id,),
        )
    ]


def _get_non_discrimination(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM non_discrimination WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_non_discrimination(self, entry_id), "non-discrimination")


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


def _correct_non_discrimination(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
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
