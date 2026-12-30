"""Practice classification register (Appendix A 2.2(a)).

Appendix A to the General Conditions (Fraud and
Corruption) 2.2(a) defines corrupt, fraudulent, collusive,
coercive and obstructive practices.  Obstructive is (a)
destroying/falsifying/altering/concealing evidence, false
statements, or threatening/harassing/intimidating a party
to impede a Bank investigation or disclosure, or (b) acts
intended to materially impede the Bank's inspection and
audit rights under 2.2(e).

Each entry is one conduct classification: reference,
classified-on date, party and conduct as typed, nothing
invented.  Practice is chosen explicitly, never defaulted;
obstructive form (investigation_impeding / audit_impeding)
is explicit only for obstructive and crossed fields are
refused.  Outcome is explicit: meets_definition with the
basis as typed, or does_not_meet with the basis as typed
named against Appendix A 2.2(a).  Correction and
cancel/restore need a written reason, history preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_fields import reason_text, required_field, text_field
from .store_register import refuse_duplicate_reference, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

_PRACTICES = ("corrupt", "fraudulent", "collusive", "coercive", "obstructive")
_FORMS = ("investigation_impeding", "audit_impeding")
_OUTCOMES = ("meets_definition", "does_not_meet")
_CLAUSE = {
    "corrupt": "2.2(a)(i)",
    "fraudulent": "2.2(a)(ii)",
    "collusive": "2.2(a)(iii)",
    "coercive": "2.2(a)(iv)",
    "obstructive": "2.2(a)(v)",
}


_required = required_field


_text = text_field


def _blank(fields: dict[str, Any], name: str) -> str:
    value = str(fields.get(name) or "").strip()
    if value:
        raise ValueError(f"{name} must stay blank here (Appendix A 2.2(a)) — refused, nothing stored")
    return value


def _choice(fields: dict[str, Any], name: str, allowed: tuple[str, ...], what: str) -> str:
    value = str(fields.get(name) or "").strip()
    if value not in allowed:
        raise ValueError(
            f"{name} must be chosen explicitly as {' or '.join(allowed)} "
            f"(got {value!r}); {what} (Appendix A 2.2(a)) — refused, nothing stored"
        )
    return value


_reason = reason_text


def _entry(fields: dict[str, Any]) -> tuple[str, ...]:
    classified_on = _required(fields, "classified_on")
    party = _required(fields, "party")
    conduct = _text(fields, "conduct")
    practice = _choice(fields, "practice", _PRACTICES, "defined practice")
    if practice == "obstructive":
        form = _choice(fields, "obstructive_form", _FORMS, "obstructive form (a) or (b)")
    else:
        form = _blank(fields, "obstructive_form")
    outcome = _choice(fields, "outcome", _OUTCOMES, "classification outcome")
    if outcome == "meets_definition":
        meets = _text(fields, "meets_basis")
        not_meet = _blank(fields, "not_meet_basis")
    else:
        meets = _blank(fields, "meets_basis")
        not_meet = _text(fields, "not_meet_basis")
    return classified_on, party, conduct, practice, form, outcome, meets, not_meet


def practice_classification_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    clause = _CLAUSE[row["practice"]]
    if row["practice"] == "obstructive":
        clause += "(a)" if row["obstructive_form"] == "investigation_impeding" else "(b)"
    base = (
        f"{row['reference']} {row['classified_on']} — {row['practice']} "
        f"practice, party {row['party']}, conduct {row['conduct']}"
    )
    if row["outcome"] == "meets_definition":
        return f"{base}; meets definition: {row['meets_basis']} (Appendix A {clause})"
    return f"{base}; does not meet definition: {row['not_meet_basis']} (Appendix A {clause})"


def _list_practice_classifications(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM practice_classifications WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_practice_classification(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM practice_classifications WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_practice_classification(self, entry_id), "Practice classification")


def _create_practice_classification(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        values = _entry(fields)
        refuse_duplicate_reference(_list_practice_classifications(self, contract_id), reference)
        history = f"classified_on {values[0]}; outcome {values[5]}"
        cur = self.conn.execute(
            "INSERT INTO practice_classifications (contract_id, reference, "
            "classified_on, party, conduct, practice, obstructive_form, "
            "outcome, meets_basis, not_meet_basis, history) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (contract_id, reference, *values, history),
        )
        self.conn.commit()
        return cur.lastrowid


def _correct_practice_classification(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        values = _entry(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected classification (was outcome {row['outcome']}): {reason}").strip()
        self.conn.execute(
            "UPDATE practice_classifications SET classified_on=?, party=?, "
            "conduct=?, practice=?, obstructive_form=?, outcome=?, "
            "meets_basis=?, not_meet_basis=?, history=? WHERE id=?",
            (*values, history, entry_id),
        )
        self.conn.commit()


def _set_practice_classification_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "practice_classifications",
            _get_practice_classification(self, entry_id),
            status,
            reason,
            "Practice classification",
        )


def _practice_classification_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_practice_classifications(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "meets_definition": sum(1 for r in rows if r["outcome"] == "meets_definition"),
        "does_not_meet": sum(1 for r in rows if r["outcome"] == "does_not_meet"),
    }
