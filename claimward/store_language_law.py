"""Language, governing law and import prohibitions (SPD GCC 3).

GCC 3.1: the language of the Contract and the law governing the
Contract are stated in the PCC.  One standing entry records them
exactly as stated -- language, governing law and the PCC
reference naming where they are stated; none is invented or
preselected, and a second standing entry is refused naming the
standing one (cancel it first when the PCC is amended).

GCC 3.2: throughout execution the Contractor shall comply with
the import of goods and services prohibitions in the Employer's
country when (a) as a matter of law or official regulations the
Borrower's country prohibits commercial relations with that
country, or (b) by an act of compliance with a United Nations
Security Council decision under Chapter VII the Borrower's
Country prohibits any import of goods from that country or any
payments to any country, person or entity in that country.
Each import check records the engineer's own check -- origin
country, subject (goods, services or payment), basis (a) or (b)
chosen explicitly, the prohibition source named, the outcome
chosen explicitly and the check date.  The program records the
check; it does not decide the law, so a not_prohibited outcome
names only that this check found no prohibition in the named
source, and a prohibited outcome is named must-not-import/pay
under its basis.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import identity_key
from .store_register import get_entry, insert_entry, list_entries, update_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = ("contract_language_law", "import_check")
SUBJECTS = ("goods", "services", "payment")
BASES = ("law_or_regulations", "unsc_chapter_vii")
OUTCOMES = ("prohibited", "not_prohibited")

_LANGUAGE_FIELDS = ("language", "governing_law", "pcc_reference")
_CHECK_FIELDS = (
    "origin_country",
    "subject",
    "basis",
    "prohibition_source",
    "outcome",
    "check_date",
)


_required = required_field


ENTRY_FIELDS = (
    "reference",
    "kind",
    "language",
    "governing_law",
    "pcc_reference",
    "origin_country",
    "subject",
    "basis",
    "prohibition_source",
    "outcome",
    "check_date",
    "description",
)


def _refuse_fields(fields: dict[str, Any], names: tuple[str, ...], kind: str) -> None:
    for name in names:
        value = str(fields.get(name) or "").strip()
        if value:
            raise ValueError(f"{name} {value!r} does not belong on a {kind} entry — refused, nothing stored")


def _choice(fields: dict[str, Any], name: str, allowed: tuple[str, ...]) -> str:
    value = str(fields.get(name) or "").strip()
    if value not in allowed:
        raise ValueError(
            f"{name} must be chosen explicitly as one of {list(allowed)} (got {value!r}) — refused, nothing stored"
        )
    return value


_reason = reason_text


def _list_language_law(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "language_law_entries", contract_id, "id")


def _get_language_law(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "language_law_entries", entry_id)


def _standing_language_law(self: Store, contract_id: int) -> dict[str, Any] | None:
    for row in _list_language_law(self, contract_id):
        if row["kind"] == "contract_language_law" and row["status"] == "standing":
            return row
    return None


@archived_guard("contract", "create_language_law")
def _create_language_law(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = _choice(fields, "kind", KINDS)
        description = _required(fields, "description")
        values: dict[str, str | None] = {name: None for name in _LANGUAGE_FIELDS + _CHECK_FIELDS}
        if kind == "contract_language_law":
            _refuse_fields(fields, _CHECK_FIELDS, kind)
            for name in _LANGUAGE_FIELDS:
                values[name] = _required(fields, name)
            standing = _standing_language_law(self, contract_id)
            if standing:
                raise ValueError(
                    f"entry {standing['reference']} already stands as the "
                    "language and governing law stated in the PCC (GCC 3.1); "
                    "cancel it first if the PCC was amended — refused, "
                    "nothing stored"
                )
            history = (
                f"language {values['language']}, governing law "
                f"{values['governing_law']}, stated in the PCC at "
                f"{values['pcc_reference']} (GCC 3.1): {description}"
            )
        else:
            _refuse_fields(fields, _LANGUAGE_FIELDS, kind)
            values["origin_country"] = _required(fields, "origin_country")
            values["subject"] = _choice(fields, "subject", SUBJECTS)
            values["basis"] = _choice(fields, "basis", BASES)
            values["prohibition_source"] = _required(fields, "prohibition_source")
            values["outcome"] = _choice(fields, "outcome", OUTCOMES)
            raw_date = str(fields.get("check_date") or "").strip()
            if not raw_date:
                raise ValueError("check_date is required — refused, nothing stored")
            values["check_date"] = parse_date(raw_date, "check_date")
            history = (
                f"import check {values['subject']} from "
                f"{values['origin_country']}, basis {values['basis']}, "
                f"source {values['prohibition_source']}, outcome "
                f"{values['outcome']} on {values['check_date']} "
                f"(GCC 3.2): {description}"
            )
        for row in _list_language_law(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "language_law_entries",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                values["language"],
                values["governing_law"],
                values["pcc_reference"],
                values["origin_country"],
                values["subject"],
                values["basis"],
                values["prohibition_source"],
                values["outcome"],
                values["check_date"],
                description,
                history,
            ),
        )


@archived_guard("language_law", "correct_language_law")
def _correct_language_law(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_language_law(self, entry_id)
        if not row:
            raise ValueError("language/law entry not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(f"entry {row['reference']} is {row['status']} — nothing changed")
        description = _required(fields, "description")
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected description (was {row['description']}): {reason}").strip()
        update_entry(self.conn, "language_law_entries", ("description", "history"), (description, history), entry_id)


@archived_guard("language_law", "set_language_law_status")
def _set_language_law_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_language_law(self, entry_id)
        if not row:
            raise ValueError("language/law entry not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"entry {row['reference']} is {row['status']}; it cannot move to {status} from there — nothing changed"
            )
        if status == "standing" and row["kind"] == "contract_language_law":
            standing = _standing_language_law(self, row["contract_id"])
            if standing:
                raise ValueError(
                    f"entry {standing['reference']} already stands as the "
                    "language and governing law stated in the PCC (GCC 3.1); "
                    "cancel it first — nothing changed"
                )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "language_law_entries", ("status", "history"), (status, history), entry_id)


def language_law_outcome(row: dict[str, Any]) -> str:
    """Named GCC 3 reading of one entry."""
    if row["kind"] == "contract_language_law":
        return (
            f"language {row['language']}, governing law {row['governing_law']}, "
            f"as stated in the PCC at {row['pcc_reference']} (GCC 3.1)"
        )
    basis = "(a) law or official regulations" if row["basis"] == "law_or_regulations" else "(b) UNSC Chapter VII"
    if row["outcome"] == "prohibited":
        return (
            f"prohibited under GCC 3.2{basis}: must not import or pay for "
            f"{row['subject']} from {row['origin_country']} while this "
            f"check stands (source: {row['prohibition_source']}, "
            f"checked {row['check_date']})"
        )
    return (
        f"not prohibited in this check under GCC 3.2{basis}: no prohibition "
        f"found in {row['prohibition_source']} for {row['subject']} from "
        f"{row['origin_country']} on {row['check_date']} — the check is "
        "recorded, the law is not decided here"
    )


def _language_law_totals(self: Store, contract_id: int) -> dict[str, Any]:
    totals = {
        "standing": 0,
        "language_law": 0,
        "import_checks": 0,
        "prohibited": 0,
        "not_prohibited": 0,
        "basis_law_or_regulations": 0,
        "basis_unsc_chapter_vii": 0,
    }
    for row in _list_language_law(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        if row["kind"] == "contract_language_law":
            totals["language_law"] += 1
        else:
            totals["import_checks"] += 1
            totals[row["outcome"]] += 1
            totals[f"basis_{row['basis']}"] += 1
    return totals
