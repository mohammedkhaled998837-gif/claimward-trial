"""Subcontractor claim items, creation, and claim page."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from .. import importing
from ..domain import compute_sub_claim, from_jsonable
from ..money import ZERO, fmt, fmt_plain, fmt_qty, parse_decimal
from .common import PageHost, _first, _select, error_page, esc, page, redirect
from .sub_claim_actions import over_allocation_lines, over_allocation_warning


class SubClaimPageMixin(PageHost):
    def _ghost_sub_claim(self, claim_id: int) -> tuple[int, str, bytes, dict[str, str]]:
        return error_page([f"sub-claim {claim_id} not found; nothing was saved"], status=404)

    def delete_sub_item(self, sub_id: int, item_id: int) -> tuple[int, str, bytes, dict[str, str]]:
        sub = self.store.get_subcontract(sub_id)
        item = next((i for i in self.store.list_sub_items(sub_id) if i["id"] == item_id), None) if sub else None
        if not sub or item is None:
            return error_page(
                [f"subcontract item {item_id} not found on subcontract {sub_id}; nothing was deleted"],
                status=404,
            )
        used = self.store.conn.execute(
            "SELECT COUNT(*) AS n FROM sub_claim_lines WHERE sub_item_id=?", (item_id,)
        ).fetchone()["n"]
        if used:
            return error_page(
                ["subcontract item is used in a sub-claim and cannot be deleted"],
                f"/subcontractors/{sub_id}",
            )
        self.store.delete_sub_item(sub_id, item_id)
        return redirect(f"/subcontractors/{sub_id}")

    def add_sub_item(self, sub_id: int, form: dict[str, Any]) -> tuple[int, str, bytes, dict[str, str]]:
        sub = self.store.get_subcontract(sub_id)
        if not sub:
            return error_page(["record not found; nothing was saved"], status=404)
        errors: list[str] = []
        fields: dict[str, Any] = {}
        for name in ("code", "description_ar", "description_en", "unit", "main_item_code"):
            fields[name] = _first(form, name).strip()
            if not fields[name]:
                errors.append(f"{name} required")
        for name in ("contract_qty", "rate"):
            try:
                fields[name] = parse_decimal(_first(form, name), name)
            except ValueError as exc:
                errors.append(str(exc))
        if isinstance(fields.get("contract_qty"), Decimal) and fields["contract_qty"] <= 0:
            errors.append("contract_qty must be positive")
        if isinstance(fields.get("rate"), Decimal) and fields["rate"] <= 0:
            errors.append("rate must be positive")
        main_codes = {i["code"] for i in self.store.list_items(sub["contract_id"])}
        if fields.get("main_item_code") not in main_codes:
            errors.append("main_item_code unknown main item")
        if errors:
            return error_page(errors, f"/subcontractors/{sub_id}")
        try:
            self.store.add_sub_item(sub_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/subcontractors/{sub_id}")
        return redirect(f"/subcontractors/{sub_id}")

    def create_sub_claim(self, sub_id: int, form: dict[str, Any]) -> tuple[int, str, bytes, dict[str, str]]:
        if not self.store.get_subcontract(sub_id):
            return error_page(["subcontract not found; nothing was saved"], status=404)
        period_from = _first(form, "period_from").strip()
        period_to = _first(form, "period_to").strip()
        try:
            period_from = importing.parse_date(period_from, "period_from")
            period_to = importing.parse_date(period_to, "period_to")
            if period_from > period_to:
                raise ValueError("period_from is after period_to; nothing was saved")
            claim_id = self.store.create_sub_claim(sub_id, period_from, period_to)
        except ValueError as exc:
            return error_page([str(exc)], f"/subcontractors/{sub_id}")
        return redirect(f"/subclaims/{claim_id}")

    def _sub_compute(self, claim: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        sub: dict[str, Any] = self.store.get_subcontract(claim["subcontract_id"])
        # Case 12: a corrected version computes under the original
        # certified snapshot's frozen terms and line rates, never
        # today's subcontract terms or item price list.  Legacy
        # snapshots without frozen terms fall back to today's terms
        # (nothing invented); their line rates still freeze.
        terms = dict(sub)
        original_rates: dict[str, Any] = {}
        if claim.get("supersedes_id"):
            parent = self.store.get_sub_claim(claim["supersedes_id"])
            if parent and parent.get("snapshot_json"):
                snap = from_jsonable(json.loads(parent["snapshot_json"]))
                if snap.get("terms"):
                    terms.update(snap["terms"])
                original_rates = {line["code"]: line["rate"] for line in snap.get("lines") or []}
        lines = [
            {
                "code": line["code"],
                "rate": original_rates.get(line["code"], line["rate"]),
                "measured_qty": line["measured_qty"],
                "main_item_code": line["main_item_code"],
                "sheet_ref": line["sheet_ref"],
            }
            for line in self.store.sub_claim_lines(claim["id"])
        ]
        live = [d for d in self.store.list_sub_deductions(claim["id"]) if not d.get("withdrawn_reason")]
        deductions = [d for d in live if d["kind"] == "certification_deduction"]
        backs = [d for d in live if d["kind"] == "back_charge"]
        previous = self.store._sub_previous(sub["id"], claim["number"])
        result: dict[str, Any] = compute_sub_claim(
            terms,
            lines,
            deductions,
            backs,
            previous,
            delay_damages_amount=Decimal(claim.get("delay_damages_amount") or ZERO),
        )
        # Freeze the terms this computation used, so a later
        # correction of this claim reads them, not today's.
        result["terms"] = {
            key: terms.get(key)
            for key in (
                "rounding_rule",
                "retention_pct",
                "advance_amount",
                "advance_recovery_pct",
                "tax_pct",
                "negative_net_rule",
                "overpayment_rule",
                "due_rule",
                "due_days",
            )
        }
        return sub, result

    def sub_claim_page(self, claim_id: int) -> tuple[int, str, bytes, dict[str, str]]:
        claim = self.store.get_sub_claim(claim_id)
        if not claim:
            return error_page(["record not found; nothing was saved"], status=404)
        sub = self.store.get_subcontract(claim["subcontract_id"])
        items = self.store.list_sub_items(sub["id"])
        lines = {line["sub_item_id"]: line for line in self.store.sub_claim_lines(claim_id)}
        try:
            _, result = self._sub_compute(claim)
            summary = result["summary"]
            if claim["status"] == "certified" and claim.get("snapshot_json"):
                # Certified print is the frozen snapshot, to the
                # piastre, even for claims certified before the
                # penalty moved onto the claim.
                summary = {
                    k: Decimal(v) if not isinstance(v, Decimal) else v
                    for k, v in from_jsonable(json.loads(claim["snapshot_json"]))["summary"].items()
                }
                summary.setdefault("carried_forward_prev", ZERO)
            summary_rows = "".join(
                f"<tr><td>{esc(label)}</td><td class='num'>{fmt(summary[key])}</td></tr>"
                for label, key in (
                    ("Measured gross", "measured_gross"),
                    ("Certification deductions", "certification_deductions"),
                    ("Certified gross", "certified_gross"),
                    ("Retention", "retention_withheld"),
                    ("Advance recovery", "advance_recovery"),
                    ("Back-charges", "back_charges"),
                    ("Tax withholding", "tax_withholding"),
                    ("Delay damages this claim", "delay_damages"),
                    ("Computed net", "computed_net"),
                    ("Carried forward previous", "carried_forward_prev"),
                    ("Carried forward", "carried_forward_cum"),
                    ("Overpayment offset", "overpayment_offset"),
                    ("Net payable", "net_payable"),
                )
            )
            paid_live = sum(
                (Decimal(pay["amount"]) for pay in self.store.list_sub_payments(claim_id) if not pay["reversed"]), ZERO
            )
            overpaid_live = max(ZERO, paid_live - summary["net_payable"])
            if overpaid_live > 0:
                summary_rows += f"<tr><td>Overpaid — recoverable</td><td class='num'>{fmt(overpaid_live)}</td></tr>"
            summary_block = f"<table>{summary_rows}</table>"
            if claim["status"] == "certified":
                # The statement handed out is the frozen certified
                # snapshot, so the screen balance reads the same copy.
                frozen = from_jsonable(json.loads(claim["snapshot_json"]))["summary"]
                balance = Decimal(frozen["net_payable"]) - paid_live
                due = self.store.sub_due_date(sub, claim)
                summary_block += (
                    "<div class='card'><h2>Payment statement</h2>"
                    f"<p>Balance due: {fmt(balance)} {esc(sub['currency'])}"
                    " | Due date: "
                    f"{esc(due) if due else 'not yet computable, base date not recorded'}"
                    f" | <a href='/subclaims/{claim_id}/statement.csv'>Export payment statement CSV</a></p></div>"
                )
        except ValueError as exc:
            summary_block = f"<div class='err'>{esc(exc)}</div>"
        legacy = claim.get("legacy_delay_damages_amount") or ""
        legacy_warning = (
            "<div class='err'>Legacy fixed penalty "
            f"{fmt(Decimal(legacy))} is not deducted silently; write it "
            "on this claim or leave zero.</div>"
            if legacy and Decimal(legacy) != ZERO and claim["status"] != "certified"
            else ""
        )
        over_block = ""
        if claim["status"] == "submitted":
            try:
                sub_row, live_result = self._sub_compute(claim)
                warnings = [
                    over_allocation_warning(code, sub_cum, owner_cum)
                    for code, sub_cum, owner_cum in over_allocation_lines(self.store, sub_row, live_result)
                ]
            except ValueError:
                warnings = []
            if warnings:
                items_html = "".join(f"<li>{esc(w)}</li>" for w in warnings)
                over_block = (
                    "<div class='warn' role='alert'><ul>" + items_html + "</ul><p>certifying "
                    "above the owner quantity proceeds only with the confirm "
                    "checkbox and a written reason, saved and shown here and "
                    "in the history.</p></div>"
                )
        saved_reason = (claim.get("over_allocation_reason") or "").strip()
        if saved_reason:
            over_block += f"<div class='warn'><p>over-allocation reason: {esc(saved_reason)}</p></div>"
        qty_inputs = "".join(
            f"<div><label>{esc(i['code'])} measured qty *</label>"
            f"<input name='qty_{i['id']}' value='{esc(lines.get(i['id'], {}).get('measured_qty', ''))}'>"
            "<label>sheet</label>"
            f"<input name='sheet_{i['id']}' value='{esc(lines.get(i['id'], {}).get('sheet_ref', ''))}'></div>"
            for i in items
        )
        ded_rows = "".join(
            f"<tr><td>{esc(d['kind'])}</td><td>{esc(d['item_code'])}</td>"
            f"<td class='num'>{fmt_qty(d['qty'])}</td>"
            f"<td class='num'>{fmt(d['amount'])}</td><td>{esc(d['reason'])}</td>"
            f"<td>{esc(d['reference'])}</td>"
            f"<td><form method='post' action='/subclaims/{claim_id}/deductions/{d['id']}/delete'>"
            "<input name='reason' placeholder='withdrawal reason'><button class='secondary'>Withdraw</button></form></td></tr>"
            for d in self.store.list_sub_deductions(claim_id)
        )
        pay_rows = "".join(
            f"<tr><td>{esc(p['paid_date'])}</td><td class='num'>{fmt(p['amount'])}</td>"
            f"<td>{esc(p['reference'])}</td><td>{'reversed: ' + esc(p['reverse_reason']) if p['reversed'] else ''}"
            f"<form method='post' action='/subclaims/{claim_id}/payments/{p['id']}/reverse'>"
            "<input name='reason' placeholder='reversal reason' required>"
            "<input name='reversed_on' required placeholder='YYYY-MM-DD' aria-label='reverse date'>"
            "<button class='secondary'>Reverse</button></form></td></tr>"
            for p in self.store.list_sub_payments(claim_id)
        )
        body = f"""
<p><a href='/subcontractors/{sub["id"]}'>← {esc(sub["code"])}</a></p>
<h1>Sub-claim {claim["number"]} — {esc(sub["name_ar"])}</h1>
<p>{esc(claim["period_from"])} ← {esc(claim["period_to"])} | {esc(claim["status"])}
| negative net rule {esc(sub["negative_net_rule"])}</p>
<p>Due: {esc(self.store.sub_frozen_terms(sub, claim)["due_rule"])} + {esc(fmt_plain(self.store.sub_frozen_terms(sub, claim)["due_days"]))} days
| certified date {esc(claim["certified_date"] or "—")}
| main payment received {esc(claim["main_received_date"] or "not recorded, due date not yet computable")}
| paid {fmt(sum((Decimal(pay["amount"]) for pay in self.store.list_sub_payments(claim_id) if not pay["reversed"]), ZERO))} | overpayment rule {esc(sub.get("overpayment_rule") or "not chosen")}</p>
{summary_block}
{legacy_warning}
{over_block}
<div class='card'><h2>Measured quantities</h2>
<form method='post' action='/subclaims/{claim_id}/quantities'>
<div class='grid'>{qty_inputs}
<div><label>Delay damages for this claim month only (0 = none)</label>
<input name='delay_damages_amount' value='{esc(claim.get("delay_damages_amount") or "0")}'></div></div>
<button>Save quantities</button></form></div>
<h2>Deductions & back-charges</h2>
<table><tr><th>Kind</th><th>Item</th><th>Qty</th><th>Amount</th><th>Reason</th><th>Reference</th><th></th></tr>{ded_rows}</table>
<div class='card'><form method='post' action='/subclaims/{claim_id}/deductions'>
<div class='grid'>
<div><label>Kind *</label>{_select("kind", [("certification_deduction", "certification deduction"), ("back_charge", "back-charge")])}</div>
<div><label>Item (for a certification deduction)</label><input name='item_code'></div>
<div><label>Qty *</label><input name='qty' required></div>
<div><label>Amount *</label><input name='amount' required></div>
<div><label>Written reason *</label><input name='reason' required></div>
<div><label>Notice date *</label><input name='notice_date' required></div>
<div><label>Remedial action *</label><input name='remedial_action' required></div>
<div><label>Unique reference *</label><input name='reference' required></div><div><label><input type='checkbox' name='duplicate_confirmed' value='1'> duplicate deduction confirmed</label><input name='duplicate_note' placeholder='distinct document'></div>
</div><button>Record</button></form></div>
<div class='card'><h2>Submission and certification</h2>
<form method='post' action='/subclaims/{claim_id}/submit'>
<label><input type='checkbox' name='confirm_no_work' value='1'> confirm no work</label>
<label><input type='checkbox' name='confirm_sanity' value='1'> confirm over 10x</label>
<button>Submit</button></form>
<form method='post' action='/subclaims/{claim_id}/certify'>
<label>Certified date *</label><input name='certified_date' required>
<label>Main payment received date</label><input name='main_received_date'>
<label>Certifier *</label><input name='certifier' required><label><input type='checkbox' name='confirm_overpaid' value='1'> confirm overpaid</label>
<label><input type='checkbox' name='confirm_over_allocation' value='1'> confirm certifying above the owner certified quantity</label>
<label>over-allocation reason (required when above)</label><input name='over_allocation_reason' value='{esc(saved_reason)}'>
<button>Certify</button></form>
<form method='post' action='/subclaims/{claim_id}/withdraw'><button class='secondary'>Withdraw</button></form>
<form method='post' action='/subclaims/{claim_id}/supersede'>
<label>Correction reason *</label><input name='reason' required>
<button class='secondary'>Supersede</button></form>
<form method='post' action='/subclaims/{claim_id}/cancel'><button class='secondary'>Cancel draft</button></form></div>
<h2>Payments</h2>
<table><tr><th>Date</th><th>Amount</th><th>Reference</th><th></th></tr>{pay_rows}</table>
<div class='card'><form method='post' action='/subclaims/{claim_id}/payments'>
<label>Amount *</label><input name='amount' required>
<label>Paid date *</label><input name='paid_date' required>
<label>Unique reference *</label><input name='reference' required>
<button>Record payment</button></form></div>"""
        return page(f"Sub-claim {claim['number']}", body)
