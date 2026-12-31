"""Temporary works / drawings approval register (SPD GCC 17).

The Contractor submits Specification and Drawings showing the
proposed Temporary Works to the Project Manager for approval
(GCC 17.1), obtains third-party approval of the Temporary Works
design where required (GCC 17.4), and every Drawing prepared by
the Contractor for the execution of the temporary or permanent
Works is subject to prior Project Manager approval before its
use (GCC 17.5).  The Contractor remains responsible for the
design of Temporary Works, and the Project Manager's approval
does not alter that responsibility (GCC 17.2-17.3).  The register
records each submittal, the Project Manager's decision, and any
required third-party approval exactly as they happen; a standing
submittal with no decision yet is named awaiting PM approval and
may not be used yet.
"""

from __future__ import annotations

import csv
import io
from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .importing_table import csv_directive_offset, csv_text_and_delimiter, header_width, parse_date, value_beyond_header
from .store_archive_guard import archived_guard
from .store_fields import date_field, reason_text, required_field
from .store_identity import identity_key, name_too_long, present
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = ("temporary_works", "contractor_drawing", "rfi", "submittal", "drawing_revision")
THIRD_PARTY = ("required", "not_required")
DECISIONS = ("approved", "rejected")


_required = required_field


_reason = reason_text


_date = partial(date_field, changed=True)


ENTRY_FIELDS = (
    "reference",
    "kind",
    "submitted_date",
    "description",
    "third_party",
    "due_date",
    "revision",
    "blocked_items",
)


def _blocked_items(self: Store, contract_id: int, raw: Any) -> str:
    codes = [c.strip() for c in str(raw or "").replace(";", ",").split(",") if c.strip()]
    if not codes:
        return ""
    known = {r[0] for r in self.conn.execute("SELECT code FROM items WHERE contract_id=?", (contract_id,))}
    unknown = [c for c in codes if c not in known]
    if unknown:
        raise ValueError(
            "blocked_items names BOQ item(s) not in this contract: " + ", ".join(unknown) + " — refused, nothing stored"
        )
    return ",".join(dict.fromkeys(codes))


def _list_temporary_works(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM temporary_works WHERE contract_id=? ORDER BY submitted_date, id",
            (contract_id,),
        )
    ]


def _get_temporary_work(self: Store, sub_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM temporary_works WHERE id=?", (sub_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, sub_id: int) -> dict[str, Any]:
    row = _get_temporary_work(self, sub_id)
    if not row:
        raise ValueError("temporary works submittal not found — nothing changed")
    if row["status"] != "standing":
        raise ValueError(
            f"submittal {row['reference']} is {row['status']}; nothing can be recorded on it — nothing changed"
        )
    return row


@archived_guard("contract", "create_temporary_work")
def _create_temporary_work(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = str(fields.get("kind") or "").strip()
        if kind not in KINDS:
            raise ValueError(
                f"kind must be chosen explicitly as one of {', '.join(KINDS)} (got {kind!r}) — refused, nothing stored"
            )
        third_party = str(fields.get("third_party") or "").strip()
        if third_party not in THIRD_PARTY:
            raise ValueError(
                "third_party must be chosen explicitly as required or "
                f"not_required (got {third_party!r}) — refused, nothing stored"
            )
        submitted_date = _date(fields, "submitted_date")
        due_raw = str(fields.get("due_date") or "").strip()
        due_date = parse_date(due_raw, "due_date") if due_raw else None
        if due_date and due_date < submitted_date:
            raise ValueError(f"due_date {due_date} is before submitted_date {submitted_date} — refused, nothing stored")
        revision = str(fields.get("revision") or "").strip() or None
        if revision and name_too_long("revision", revision):
            raise ValueError(name_too_long("revision", revision))
        blocked = _blocked_items(self, contract_id, fields.get("blocked_items"))
        description = _required(fields, "description")
        for row in _list_temporary_works(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"submittal {reference} is the same submittal as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one submittal) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "temporary_works",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                submitted_date,
                description,
                third_party,
                due_date,
                revision,
                blocked,
                f"{kind} {reference} submitted {submitted_date}; third party {third_party}"
                + (f"; due {due_date}" if due_date else "")
                + (f"; revision {revision}" if revision else "")
                + (f"; blocks {blocked}" if blocked else ""),
            ),
        )


@archived_guard("temporary_work", "record_temporary_works_decision")
def _record_temporary_works_decision(self: Store, sub_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, sub_id)
        if row["decision"]:
            raise ValueError(
                f"submittal {row['reference']} already has decision "
                f"{row['decision']} on {row['decision_date']}; withdraw it "
                "with a reason before recording another — nothing changed"
            )
        decision = str(fields.get("decision") or "").strip()
        if decision not in DECISIONS:
            raise ValueError(
                "decision must be chosen explicitly as approved or "
                f"rejected (got {decision!r}) — refused, nothing changed"
            )
        decision_date = _date(fields, "decision_date")
        if decision_date < row["submitted_date"]:
            raise ValueError(
                f"decision_date {decision_date} is before the submitted "
                f"date {row['submitted_date']} of submittal "
                f"{row['reference']} — refused, nothing changed"
            )
        history = (row["history"] + f"\nPM decision {decision} {decision_date}").strip()
        update_entry(
            self.conn,
            "temporary_works",
            ("decision", "decision_date", "history"),
            (decision, decision_date, history),
            sub_id,
        )


@archived_guard("temporary_work", "withdraw_temporary_works_decision")
def _withdraw_temporary_works_decision(self: Store, sub_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_temporary_work(self, sub_id)
        if not row:
            raise ValueError("temporary works submittal not found — nothing changed")
        reason = _reason(reason)
        if not row["decision"]:
            raise ValueError(
                f"submittal {row['reference']} has no decision; there is nothing to withdraw — nothing changed"
            )
        history = (
            row["history"] + f"\ndecision withdrawn (was {row['decision']} {row['decision_date']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE temporary_works SET decision=NULL, decision_date=NULL, history=? WHERE id=?",
            (history, sub_id),
        )
        self.conn.commit()


@archived_guard("temporary_work", "record_third_party_approval")
def _record_third_party_approval(self: Store, sub_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, sub_id)
        if row["third_party"] != "required":
            raise ValueError(
                f"third-party approval is not required for submittal "
                f"{row['reference']} (recorded not_required) — refused, nothing changed"
            )
        if row["third_party_date"]:
            raise ValueError(
                f"submittal {row['reference']} already has third-party "
                f"approval on {row['third_party_date']}; withdraw it "
                "with a reason before recording another — nothing changed"
            )
        third_party_date = _date(fields, "third_party_date")
        if third_party_date < row["submitted_date"]:
            raise ValueError(
                f"third_party_date {third_party_date} is before the submitted "
                f"date {row['submitted_date']} of submittal "
                f"{row['reference']} — refused, nothing changed"
            )
        history = (row["history"] + f"\nthird-party approval {third_party_date}").strip()
        update_entry(self.conn, "temporary_works", ("third_party_date", "history"), (third_party_date, history), sub_id)


@archived_guard("temporary_work", "withdraw_third_party_approval")
def _withdraw_third_party_approval(self: Store, sub_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_temporary_work(self, sub_id)
        if not row:
            raise ValueError("temporary works submittal not found — nothing changed")
        reason = _reason(reason)
        if not row["third_party_date"]:
            raise ValueError(
                f"submittal {row['reference']} has no third-party approval; "
                "there is nothing to withdraw — nothing changed"
            )
        history = (
            row["history"] + f"\nthird-party approval withdrawn (was {row['third_party_date']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE temporary_works SET third_party_date=NULL, history=? WHERE id=?",
            (history, sub_id),
        )
        self.conn.commit()


@archived_guard("temporary_work", "set_temporary_works_status")
def _set_temporary_works_status(self: Store, sub_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_temporary_work(self, sub_id)
        if not row:
            raise ValueError("temporary works submittal not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"submittal {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "temporary_works", ("status", "history"), (status, history), sub_id)


def temporary_works_standing(row: dict[str, Any]) -> str:
    """Named standing of one submittal row."""
    if row["status"] != "standing":
        return f"submittal {row['status']}"
    if not row["decision"]:
        return "awaiting PM approval — prior approval required before use (GCC 17.5)"
    if row["decision"] == "rejected":
        return "rejected by the Project Manager — not approved for use (GCC 17.1/17.5)"
    if row["third_party"] == "required" and not row["third_party_date"]:
        return "PM approved; awaiting third-party approval (GCC 17.4)"
    return "approved — may be used; approval does not alter the Contractor's design responsibility (GCC 17.3)"


def _temporary_works_totals(self: Store, contract_id: int, as_of: str | None = None) -> dict[str, int]:
    as_of = as_of or date.today().isoformat()
    totals = {
        "standing": 0,
        "approved": 0,
        "rejected": 0,
        "awaiting_pm": 0,
        "awaiting_third_party": 0,
        "overdue": 0,
    }
    for row in _list_temporary_works(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        if not row["decision"] and row.get("due_date") and row["due_date"] < as_of:
            totals["overdue"] += 1
        if not row["decision"]:
            totals["awaiting_pm"] += 1
        elif row["decision"] == "rejected":
            totals["rejected"] += 1
        elif row["third_party"] == "required" and not row["third_party_date"]:
            totals["awaiting_third_party"] += 1
        else:
            totals["approved"] += 1
    return totals


def _blocked_boq_items(self: Store, contract_id: int) -> list[str]:
    """BOQ codes blocked by a standing, undecided register entry."""
    blocked: list[str] = []
    for row in _list_temporary_works(self, contract_id):
        if row["status"] != "standing" or row["decision"]:
            continue
        for code in (row.get("blocked_items") or "").split(","):
            if code and code not in blocked:
                blocked.append(code)
    return blocked


IMPORT_COLUMNS = (
    "reference",
    "kind",
    "submitted_date",
    "due_date",
    "revision",
    "description",
    "third_party",
    "blocked_items",
)


@archived_guard("contract", "import_temporary_works_csv")
def _import_temporary_works_csv(self: Store, contract_id: int, text: str) -> int:
    """Import register rows; any error imports nothing (0 imported)."""
    offset = csv_directive_offset(text)
    text, delimiter = csv_text_and_delimiter(text)
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
    header = [str(f or "").strip().lstrip("\ufeff") for f in next(reader, [])]
    width = header_width(header)
    header = header[:width]
    if header not in (list(IMPORT_COLUMNS), [*IMPORT_COLUMNS, "decision", "decision_date", "status"]):
        raise ValueError("header must be exactly " + ",".join(IMPORT_COLUMNS) + " — 0 imported, nothing stored")
    rows: list[dict[Any, Any]] = []
    previous_end = reader.line_num
    for raw in reader:
        # Physical line in the file: a quoted description cell
        # (Alt+Enter) spans lines, and blank lines still count.
        number = offset + previous_end + 1
        previous_end = reader.line_num
        # An all-empty row is Excel padding from formatted cells
        # below the data, as in the materials import; a row with
        # one value and the rest empty still errors by its true
        # line below, so the line number travels with the row.
        if not any(str(v or "").strip() for v in raw):
            continue
        row: dict[Any, Any] = {header[i]: raw[i] if i < len(raw) else None for i in range(len(header)) if header[i]}
        stray = value_beyond_header(raw, width)
        if stray is not None:
            row["_unnamed"] = stray
        row["_line"] = number
        rows.append(row)
    errors: list[str] = []
    seen: set[str] = set()
    existing = {identity_key(r["reference"]) for r in _list_temporary_works(self, contract_id)}
    for row in rows:
        number = int(row.get("_line") or 0)
        reference = str(row.get("reference") or "").strip()
        if identity_key(reference) in existing or identity_key(reference) in seen:
            errors.append(f"line {number}: reference {reference} already recorded")
        seen.add(identity_key(reference))
        try:
            _blocked_items(self, contract_id, row.get("blocked_items"))
            if str(row.get("kind") or "").strip() not in KINDS:
                errors.append(f"line {number}: kind {row.get('kind')!r} not one of {', '.join(KINDS)}")
            if str(row.get("third_party") or "").strip() not in THIRD_PARTY:
                errors.append(f"line {number}: third_party must be required or not_required")
            submitted = parse_date(str(row.get("submitted_date") or "").strip(), "submitted_date")
            if str(row.get("due_date") or "").strip():
                due = parse_date(str(row["due_date"]).strip(), "due_date")
                if due < submitted:
                    errors.append(f"line {number}: due_date {due} is before submitted_date {submitted}")
            revision = str(row.get("revision") or "").strip()
            if revision and name_too_long("revision", revision):
                errors.append(f"line {number}: {name_too_long('revision', revision)}")
            if "_unnamed" in row:
                errors.append(
                    f"line {number}: value {row['_unnamed']!r} sits in a column with no header "
                    f"(more fields than the {len(header)} header columns)"
                )
            decision = str(row.get("decision") or "").strip()
            decision_date = str(row.get("decision_date") or "").strip()
            if decision and decision not in DECISIONS:
                errors.append(f"line {number}: decision {decision!r} must be approved or rejected as exported")
            if decision and not decision_date:
                errors.append(f"line {number}: decision_date is required with a decision")
            if decision_date and not decision:
                errors.append(f"line {number}: decision is required with a decision_date")
            if decision and decision_date:
                decided = parse_date(decision_date, "decision_date")
                if decided < submitted:
                    errors.append(f"line {number}: decision_date {decided} is before submitted_date {submitted}")
            status = str(row.get("status") or "standing").strip() or "standing"
            if status not in ("standing", "cancelled"):
                errors.append(f"line {number}: status {status!r} must be standing or cancelled as exported")
            if not reference or not str(row.get("description") or "").strip():
                errors.append(f"line {number}: reference and description are required")
            for field in ("reference", "description"):
                value = str(row.get(field) or "").strip()
                if value and name_too_long(field, value):
                    errors.append(f"line {number}: {name_too_long(field, value)}")
        except ValueError as exc:
            errors.append(f"line {number}: {exc}")
    if errors:
        raise ValueError("; ".join(errors) + " — 0 imported, nothing stored")
    for row in rows:
        sub_id = _create_temporary_work(self, contract_id, {k: v for k, v in row.items() if k and k != "_line"})
        sub_id = present(sub_id, "sub_id")
        decision = str(row.get("decision") or "").strip()
        if decision:
            _record_temporary_works_decision(
                self, sub_id, {"decision": decision, "decision_date": str(row.get("decision_date") or "").strip()}
            )
        if str(row.get("status") or "standing").strip() == "cancelled":
            _set_temporary_works_status(self, sub_id, "cancelled", "imported as cancelled from CSV export")
    return len(rows)
