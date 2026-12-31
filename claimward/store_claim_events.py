"""SQLite storage: one domain of the store.

Decimals are stored as TEXT so no binary floating point ever touches
money or quantities in the database either.
"""

from __future__ import annotations

import sqlite3
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING, Any

from .domain import prolongation_totals
from .money import ZERO
from .store_archive_guard import archived_guard
from .store_contracts import identity_key, reason_too_long
from .store_identity import field_date as _claim_date
from .store_identity import present

if TYPE_CHECKING:
    from .store import Store

# A day count past ten years is a paste accident, not a contract term
# (same bound as payment_due_days, settings 301); refuse it by name
# with the bound instead of storing it silently.
MAX_EVENT_DAYS = 3650


def _written_text_too_long(fields: dict[str, Any], names: tuple[str, ...]) -> list[str]:
    """Written register text past the same 50,000-character limit as
    every other written reason/title in the month is refused naming
    the field and its actual length, all of them at once, before any
    write — a paste accident must not land in the claim record."""
    errors = []
    for name in names:
        too_long = reason_too_long(name, str(fields.get(name) or "").strip())
        if too_long:
            errors.append(too_long)
    return errors


def _event_days(fields: dict[str, Any], name: str) -> int | None:
    value = fields.get(name)
    if value is None or str(value).strip() == "":
        return None
    text = str(value).strip()
    if not text.isdigit() or int(text) > MAX_EVENT_DAYS:
        raise ValueError(
            f"{name} {text} is not a whole number of days between 0 "
            f"and {MAX_EVENT_DAYS} — refused by name, nothing stored"
        )
    return int(text)


@archived_guard("contract", "create_claim_event")
def _create_claim_event(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        text_errors = _written_text_too_long(
            fields,
            ("number", "title_ar", "title_en", "cause", "notice_reference", "notice_before_event_rule"),
        )
        if text_errors:
            raise ValueError("; ".join(text_errors))
        number = (fields.get("number") or "").strip()
        if not number:
            raise ValueError("claim number is required — nothing stored")
        start = _claim_date(fields, "event_start", required=True)
        start = present(start, "start")
        end = _claim_date(fields, "event_end")
        notice = _claim_date(fields, "notice_date")
        if end and end < start:
            raise ValueError(
                f"event_end {end.isoformat()} is before event_start {start.isoformat()} — refused, nothing stored"
            )
        history = ""
        if notice and notice < start:
            rule = str(fields.get("notice_before_event_rule") or "").strip()
            if not rule:
                raise ValueError(
                    f"notice_date {notice.isoformat()} is before "
                    f"event_start {start.isoformat()} — refused unless "
                    "a named rule (notice_before_event_rule) from your "
                    "contract is written; nothing stored"
                )
            history = (
                f"notice_before_event_rule: {rule} "
                f"(notice_date {notice.isoformat()} before "
                f"event_start {start.isoformat()})"
            )
        ref = (fields.get("notice_reference") or "").strip()
        days = {name: _event_days(fields, name) for name in ("notice_window_days", "eot_days_claimed")}
        # Identity ignores case, spaces, zero-width and accent form
        # EV363, ev363 and EV<ZWSP>363 are one event,
        # never three indistinguishable rows in the register.
        existing = [
            dict(r)
            for r in self.conn.execute(
                "SELECT number, notice_reference FROM claim_events WHERE contract_id=?", (contract_id,)
            )
        ]
        dup = next((e for e in existing if identity_key(e["number"]) == identity_key(number)), None)
        if dup:
            raise ValueError(
                f"claim event {number} is the same event as recorded "
                f"{dup['number']} (case/space/zero-width variants are "
                "one event) — same number twice refused, totals "
                "unchanged"
            )
        if ref:
            dup = next(
                (
                    e
                    for e in existing
                    if e["notice_reference"] and identity_key(e["notice_reference"]) == identity_key(ref)
                ),
                None,
            )
            if dup:
                raise ValueError(
                    f"notice reference {ref} is the same notice as "
                    f"recorded {dup['notice_reference']} on "
                    f"{dup['number']} — same notice twice refused"
                )
        cols = [
            "number",
            "title_ar",
            "title_en",
            "cause",
            "event_start",
            "event_end",
            "notice_date",
            "notice_reference",
            "notice_window_days",
            "eot_days_claimed",
            "history",
        ]
        try:
            cur = self.conn.execute(
                f"INSERT INTO claim_events (contract_id,{','.join(cols)}) VALUES (?,{','.join('?' * len(cols))})",
                [contract_id]
                + [
                    history if c == "history" else days[c] if c in days else str(fields.get(c) or "").strip()
                    for c in cols
                ],
            )
        except sqlite3.IntegrityError:
            raise ValueError(
                f"claim event {number} already recorded — same number twice refused, totals unchanged"
            ) from None
        self.conn.commit()
        return cur.lastrowid


def _list_claim_events(self: Store, contract_id: int) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for r in self.conn.execute("SELECT * FROM claim_events WHERE contract_id=? ORDER BY id", (contract_id,)):
        ev = dict(r)
        ev["lines"] = [
            dict(x)
            for x in self.conn.execute(
                "SELECT * FROM prolongation_lines WHERE claim_event_id=? ORDER BY id", (ev["id"],)
            )
        ]
        out.append(ev)
    return out


def _get_claim_event(self: Store, event_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM claim_events WHERE id=?", (event_id,)).fetchone()
    return dict(row) if row else None


def _require_open_claim_event(self: Store, event_id: int) -> dict[str, Any]:
    ev = self.get_claim_event(event_id)
    if not ev:
        raise ValueError("claim event not found")
    if ev["status"] != "submitted":
        raise ValueError(
            f"claim event {ev['number']} is {ev['status']}"
            + (f" ({ev['decision']} {ev['decision_reference']})" if ev["decision_reference"] else "")
            + "; a decided or withdrawn event is not re-decided or "
            "re-lined silently — reopen it with a written reason "
            "(new fact) first, history is preserved"
        )
    return ev


@archived_guard("event", "add_prolongation_line")
def _add_prolongation_line(self: Store, event_id: int, fields: dict[str, Any]) -> int | None:
    _require_open_claim_event(self, event_id)
    text_errors = _written_text_too_long(
        fields, ("description_ar", "description_en", "assessed_basis", "evidence_reference")
    )
    if text_errors:
        raise ValueError("; ".join(text_errors))
    for name in ("assessed_basis", "evidence_reference"):
        if not str(fields.get(name) or "").strip():
            raise ValueError(
                f"{name} is blank — a prolongation line needs its "
                "assessed basis and evidence reference written; "
                "refused by name, line not stored"
            )
    for name in ("quantity", "rate", "assessed_quantity", "assessed_rate"):
        value = str(fields.get(name) or "").strip()
        if not value:
            raise ValueError(f"{name} is empty — empty cell is an error, the program does not fill it; line not stored")
        try:
            number = Decimal(value)
        except InvalidOperation:
            raise ValueError(f"{name} {value!r} is not a number — refused by name, line not stored") from None
        if not number.is_finite():
            raise ValueError(f"{name} {value!r} is not a finite number — refused by name, line not stored")
        if number < 0:
            raise ValueError(
                f"{name} {value} is negative — refused by name, line "
                "not stored, totals unchanged (a correction is a new "
                "line after reopening, not a silent negative)"
            )
    # A line worth over 10x the whole contract is an extra-zero
    # accident until the user confirms it explicitly (
    # same sanity bound as claim gross at submit).
    ev = _require_open_claim_event(self, event_id)
    contract = self.get_contract(ev["contract_id"])
    contract = present(contract, "contract")
    contract_amount = Decimal(str(contract["contract_amount"]))
    for qty_name, rate_name in (("quantity", "rate"), ("assessed_quantity", "assessed_rate")):
        amount = Decimal(str(fields[qty_name]).strip()) * Decimal(str(fields[rate_name]).strip())
        if contract_amount > 0 and amount > contract_amount * 10 and str(fields.get("confirm_sanity") or "") != "1":
            raise ValueError(
                f"prolongation {qty_name} x {rate_name} = {amount} "
                f"exceeds 10x contract value {contract_amount} — "
                "check extra zeros or confirm_sanity explicitly; "
                "line not stored"
            )
    cols = [
        "description_ar",
        "description_en",
        "quantity",
        "rate",
        "assessed_quantity",
        "assessed_rate",
        "assessed_basis",
        "evidence_reference",
    ]
    cur = self.conn.execute(
        f"INSERT INTO prolongation_lines (claim_event_id,{','.join(cols)}) VALUES (?,{','.join('?' * len(cols))})",
        [event_id] + [str(fields.get(c) or "").strip() for c in cols],
    )
    self.conn.commit()
    return cur.lastrowid


@archived_guard("event", "decide_claim_event")
def _decide_claim_event(self: Store, event_id: int, fields: dict[str, Any]) -> None:
    ev = _require_open_claim_event(self, event_id)
    text_errors = _written_text_too_long(
        fields,
        ("decision_reference", "eot_override_reason", "certified_override_reason", "certified_in_claim"),
    )
    if text_errors:
        raise ValueError("; ".join(text_errors))
    decision = str(fields.get("decision") or "").strip()
    if decision not in ("granted", "partly", "rejected"):
        raise ValueError(f"decision {decision!r} is not granted, partly or rejected — refused, nothing changed")
    decision_date = _claim_date(fields, "decision_date", required=True)
    decision_date = present(decision_date, "decision_date")
    reference = str(fields.get("decision_reference") or "").strip()
    if not reference:
        raise ValueError("decision_reference is required — refused, nothing changed")
    _granted = fields.get("eot_days_granted")
    granted_raw = "" if _granted is None else str(_granted).strip()
    if not granted_raw.isdigit():
        raise ValueError(
            f"eot_days_granted {granted_raw!r} is not a whole number of days >= 0 — refused, nothing changed"
        )
    granted = int(granted_raw)
    if granted > MAX_EVENT_DAYS:
        raise ValueError(f"eot_days_granted {granted} exceeds {MAX_EVENT_DAYS} days — refused by name, nothing changed")
    eot_override = str(fields.get("eot_override_reason") or "").strip()
    claimed_days = ev["eot_days_claimed"]
    if claimed_days is not None and granted > claimed_days and not eot_override:
        raise ValueError(
            f"eot_days_granted {granted} exceeds eot_days_claimed "
            f"{claimed_days} on {ev['number']} — refused unless a "
            "named eot_override_reason is written; nothing changed"
        )
    _certified = fields.get("certified_amount")
    certified_raw = "" if _certified is None else str(_certified).strip()
    certified: Decimal | None = None
    if certified_raw:
        try:
            certified = Decimal(certified_raw)
        except InvalidOperation:
            raise ValueError(
                f"certified_amount {certified_raw!r} is not a number — refused by name, nothing changed"
            ) from None
        if not certified.is_finite() or certified < 0:
            raise ValueError(
                f"certified_amount {certified_raw} is negative or not finite — refused by name, nothing changed"
            )
    if decision == "rejected" and (granted != 0 or certified not in (None, ZERO)):
        raise ValueError(
            f"decision rejected on {ev['number']} means eot_days_granted "
            f"0 and certified_amount 0 — got granted {granted} and "
            f"certified {certified_raw or 'blank'}; refused, "
            "nothing changed"
        )
    override = str(fields.get("certified_override_reason") or "").strip()
    assessed = None
    if certified is not None and certified > 0:
        contract = self.get_contract(ev["contract_id"])
        contract = present(contract, "contract")
        lines = [
            dict(x)
            for x in self.conn.execute(
                "SELECT * FROM prolongation_lines WHERE claim_event_id=? ORDER BY id", (event_id,)
            )
        ]
        assessed = prolongation_totals(lines, contract["rounding_rule"])["assessed"]
        if certified > assessed and not override:
            raise ValueError(
                f"certified_amount {certified_raw} exceeds the assessed "
                f"total {assessed} on {ev['number']} — refused unless "
                "a named override (certified_override_reason) is "
                "written; nothing changed"
            )
    # History keeps every decision with its certified amount, so a
    # re-decision never overwrites the old certified figure silently.
    hist = (
        ev["history"] + f"\ndecided {decision} {reference} "
        f"on {decision_date.isoformat()} granted {granted} "
        f"certified {certified_raw or '—'}"
        + (
            f" eot_override_reason: {eot_override} (granted {granted} above claimed {claimed_days})"
            if eot_override and claimed_days is not None and granted > claimed_days
            else ""
        )
        + (
            f" certified_override_reason: {override} (certified {certified_raw} above assessed {assessed})"
            if override and assessed is not None and certified is not None and certified > assessed
            else ""
        )
    ).strip()
    self.conn.execute(
        "UPDATE claim_events SET status='decided', decision=?, "
        "eot_days_granted=?, decision_date=?, decision_reference=?, "
        "certified_amount=?, certified_in_claim=?, history=? WHERE id=?",
        (
            decision,
            granted,
            decision_date.isoformat(),
            reference,
            certified_raw or None,
            str(fields.get("certified_in_claim") or "").strip(),
            hist,
            event_id,
        ),
    )
    self.conn.commit()


@archived_guard("event", "set_claim_event_status")
def _set_claim_event_status(self: Store, event_id: int, status: str, reason: str) -> None:
    if not (reason or "").strip():
        raise ValueError("Refused — reason is required")
    too_long = reason_too_long("reason", reason.strip())
    if too_long:
        raise ValueError(too_long)
    ev = self.get_claim_event(event_id)
    ev = present(ev, "event")
    hist = (ev["history"] + f"\n{status}: {reason}").strip()
    self.conn.execute("UPDATE claim_events SET status=?, history=? WHERE id=?", (status, hist, event_id))
    self.conn.commit()
