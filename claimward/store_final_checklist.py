"""SQLite storage: one domain of the store.

Decimals are stored as TEXT so no binary floating point ever touches
money or quantities in the database either.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .domain import FINAL_CHECKLIST_KEYS
from .money import ZERO, fmt
from .store_contracts import MAX_TITLE_CHARS, reason_too_long
from .store_payments_portfolio import _claim_summary

if TYPE_CHECKING:
    from .store import Store

# A day count past ten years is a paste accident, not a contract term
# (same bound as payment_due_days, settings 301); refuse it by name
# with the bound instead of storing it silently.
MAX_EVENT_DAYS = 3650


def _final_checklist_blockers(self: Store, contract_id: int) -> dict[str, list[str]]:
    """Live blockers per checklist item, from the same figures the
    closing numbers show (latest certified claim summary + payments):
    unpaid/overpaid certified amount blocks payments, retention still
    held blocks retention, advance balance blocks advance, and a claim
    event not yet decided blocks claim_events. Returns
    {item_key: [message, ...]} naming the amount or event."""
    certified = [c for c in self.list_claims(contract_id) if c["status"] == "certified"]
    summary = _claim_summary(certified[-1]) if certified else {}
    paid = sum((Decimal(p["amount"]) for p in self.list_payments(contract_id) if not p["reversed"]), ZERO)
    outstanding = Decimal(summary.get("net_paid_cum", ZERO)) - paid
    held = Decimal(summary.get("retention_held_cum", ZERO))
    advance = Decimal(summary.get("advance_balance", ZERO))
    blockers: dict[str, list[str]] = {}
    if outstanding > 0:
        blockers["payments"] = [
            f"unpaid certified amount {fmt(outstanding)} still outstanding — فيه مبلغ معتمد لسه ما اتدفعش"
        ]
    elif outstanding < 0:
        blockers["payments"] = [f"overpaid by {fmt(-outstanding)} against certified net — المدفوع زيادة عن المعتمد"]
    if held != 0:
        blockers["retention"] = [f"retention still held {fmt(held)} — المحتجز لسه ما اتصرفش"]
    if advance != 0:
        blockers["advance"] = [f"advance balance still owed {fmt(advance)} — رصيد الدفعة المقدمة لسه ما استردش"]
    open_events = [ev for ev in self.list_claim_events(contract_id) if ev["status"] != "decided"]
    if open_events:
        blockers["claim_events"] = [
            f"claim event {ev['number']} still {ev['status']} (not decided) — المطالبة لسه ما اتقررتش"
            for ev in open_events
        ]
    return blockers


def _list_final_checklist(self: Store, contract_id: int) -> list[dict[str, Any]]:
    rows = {
        r["item_key"]: dict(r)
        for r in self.conn.execute("SELECT * FROM final_checklist_items WHERE contract_id=?", (contract_id,))
    }
    out: list[dict[str, Any]] = []
    for key in FINAL_CHECKLIST_KEYS:
        out.append(
            rows.get(key)
            or {
                "contract_id": contract_id,
                "item_key": key,
                "status": "open",
                "evidence_ref": "",
                "recorded_date": "",
                "reason": "",
                "pm_response_kind": "",
                "pm_response_date": "",
                "history": "",
            }
        )
    return out


def _set_final_checklist_item(self: Store, contract_id: int, item_key: str, fields: dict[str, Any]) -> None:
    if item_key not in FINAL_CHECKLIST_KEYS:
        raise ValueError(f"unknown final checklist item: {item_key}")
    status = (fields.get("status") or "").strip()
    evidence = (fields.get("evidence_ref") or "").strip()
    recorded = (fields.get("recorded_date") or "").strip()
    reason = (fields.get("reason") or "").strip()
    pm_kind = (fields.get("pm_response_kind") or "").strip()
    pm_date = (fields.get("pm_response_date") or "").strip()
    errors = []
    if status not in ("open", "done", "not_applicable"):
        errors.append("status must be chosen: open, done, or not_applicable — الحالة لازم تتختار")
    for label, value in (("recorded date", recorded), ("PM response date", pm_date)):
        if value:
            try:
                date.fromisoformat(value)
            except ValueError:
                errors.append(f"{label} must be YYYY-MM-DD: {value}")
    reason_too_long_error = reason_too_long("reason", reason)
    if reason_too_long_error:
        errors.append(reason_too_long_error)
    if len(evidence) > MAX_TITLE_CHARS:
        errors.append(
            f"evidence reference is {len(evidence)} characters, over "
            f"the {MAX_TITLE_CHARS}-character limit; shorten it, "
            "nothing was recorded"
        )
    if status == "done":
        if not evidence:
            errors.append("evidence reference is required for done — مرجع الدليل مطلوب")
        if not recorded:
            errors.append("recorded date is required for done — التاريخ مطلوب")
    if status == "not_applicable" and not reason:
        errors.append("reason is required for not-applicable — سبب عدم الانطباق مطلوب")
    if status == "open" and not reason:
        errors.append("reason is required to reopen — سبب إعادة الفتح مطلوب")
    if pm_kind and pm_kind not in ("certificate", "corrections"):
        errors.append("PM response must be certificate or corrections")
    if bool(pm_kind) != bool(pm_date):
        errors.append("PM response kind and date go together")
    if pm_date and recorded and pm_date < recorded:
        errors.append("PM response date is before the final account submission date")
    if status in ("done", "not_applicable"):
        for blocker in self.final_checklist_blockers(contract_id).get(item_key, []):
            errors.append(
                f"cannot mark {item_key} {status} while a live "
                f"blocker is open: {blocker}; settle it first, "
                "nothing was recorded — البند ما يتمش والمانع مفتوح"
            )
    if errors:
        raise ValueError("; ".join(errors))
    current = {r["item_key"]: r for r in self.list_final_checklist(contract_id)}[item_key]
    # Reopening keeps the evidence on the record; history is never erased.
    if status == "open":
        evidence = evidence or current["evidence_ref"]
        pm_kind = pm_kind or current["pm_response_kind"]
        pm_date = pm_date or current["pm_response_date"]
    line = (
        f"{recorded or pm_date or '-'} {status}"
        + (f" evidence {evidence}" if evidence else "")
        + (f" PM {pm_kind} {pm_date}" if pm_kind else "")
        + (f" reason: {reason}" if reason else "")
    )
    history = (current["history"] + "\n" + line).strip()
    with self.conn:
        self.conn.execute(
            "INSERT INTO final_checklist_items (contract_id, item_key,"
            " status, evidence_ref, recorded_date, reason,"
            " pm_response_kind, pm_response_date, history)"
            " VALUES (?,?,?,?,?,?,?,?,?)"
            " ON CONFLICT(contract_id, item_key) DO UPDATE SET"
            " status=excluded.status, evidence_ref=excluded.evidence_ref,"
            " recorded_date=excluded.recorded_date,"
            " reason=excluded.reason,"
            " pm_response_kind=excluded.pm_response_kind,"
            " pm_response_date=excluded.pm_response_date,"
            " history=excluded.history",
            (contract_id, item_key, status, evidence, recorded, reason, pm_kind, pm_date, history),
        )
    self.audit(contract_id, "final checklist item", f"{item_key}: {line}")
