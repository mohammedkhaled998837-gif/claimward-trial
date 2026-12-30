"""Variation-order blocks for the contract detail page."""

from __future__ import annotations

from typing import Any

from ..money import fmt, fmt_qty
from .common import esc


def variation_blocks(variations: list[dict[str, Any]], contract: dict[str, Any]) -> list[str]:
    vo_blocks = []
    for vo in variations:
        lines = "".join(
            f"<tr><td class='code'>{esc(line['code'])}</td><td>{esc(line['description'])}</td>"
            f"<td>{esc(line['unit'])}</td>"
            f"<td class='num'>{fmt_qty(line['qty_delta'])}</td>"
            f"<td class='num'>{fmt(line['rate']) if line['rate'] else '—'}</td></tr>"
            for line in vo["lines"]
        )
        withdrawn = bool(vo.get("withdrawn"))
        if withdrawn:
            status_label = "withdrawn / superseded: kept visible with its lines and value, out of the money"
        elif vo["approved"]:
            status_label = "approved"
        else:
            status_label = "not yet approved: kept out of the money until its approval is recorded"
        approve_form = ""
        if not vo["approved"] and not withdrawn:
            approve_form = f"""
<form method='post' action='/variations/{vo["id"]}/approve'>
<label>Approval date</label>
<input name='approval_date' placeholder='YYYY-MM-DD or DD/MM/YYYY'>
<label>Approval reference</label>
<input name='approval_ref'>
<label>VO reused code at a different rate</label>
<select name='vo_resolution'>
<option value=''>— ask me (decision required) —</option>
<option value='additional_qty_boq_rate'>Additional quantity of the existing item at the BOQ rate</option>
<option value='rate_change'>Approved rate change from now on — quantities certified before stay at their old rate</option>
<option value='rate_change_includes_certified'>Approved rate change including quantities certified before — the difference is a named line in the next claim</option>
</select>
<label><input type='checkbox' name='confirm_sanity' value='1'> confirm VO value over 10x contract amount</label>
<button class='secondary' type='submit'>Record approval</button>
</form>"""
        amend_form = ""
        withdraw_form = ""
        if not withdrawn:
            line_inputs = "".join(
                f"<div><label>{esc(line['code'])} — quantity change qty_delta (0 = rate change only) *</label>"
                f"<input name='line_qty_{line['id']}' "
                f"value='{esc(line['qty_delta'])}' required>"
                f"<label>{esc(line['code'])} — rate</label>"
                f"<input name='line_rate_{line['id']}' "
                f"value='{esc(line['rate'] or '')}'></div>"
                for line in vo["lines"]
            )
            amend_form = f"""
<form method='post' action='/variations/{vo["id"]}/amend' class='noprint'>
<label>Title</label><input name='title' value='{esc(vo["title"])}'>
<label>Approval date</label>
<input name='approval_date' value='{esc(vo["approval_date"])}'>
<label>Approval reference</label>
<input name='approval_ref' value='{esc(vo["approval_ref"])}'>
<p><small>Correct each line's quantity and rate; the VO value and revised contract
sum are recomputed and old -> new is audited. Leave the rate blank only
if it was blank originally (the rate stays unchanged). A blank quantity is an
error, never filled in.</small></p>
{line_inputs}
<label><input type='checkbox' name='confirm_sanity' value='1'> confirm VO value over 10x contract amount</label>
<button class='secondary' type='submit'>Amend</button>
</form>"""
            withdraw_form = f"""
<form method='post' action='/variations/{vo["id"]}/withdraw' class='noprint'>
<label>Withdrawal reason *</label>
<input name='withdraw_reason' required>
<button class='secondary' type='submit'>Withdraw variation and reverse its effect</button>
<small>a withdrawn VO stays visible as superseded, out of the money.
It stays visible with its lines, value and withdrawal reason.</small>
</form>"""
        reason_line = f"<p>withdrawal reason: {esc(vo.get('withdrawn_reason') or '')}</p>" if withdrawn else ""
        vo_blocks.append(f"""
<div class='card'><strong>Variation order {esc(vo["number"])}</strong>
{esc(vo["title"])} —
{status_label}
{f"— value {fmt(vo['value'])} {esc(contract['currency'])}" if vo["approved"] or withdrawn else ""}
<table><tr><th>Item</th><th>Description</th><th>Unit</th><th>Quantity change</th>
<th>Rate</th></tr>{lines}</table>{reason_line}{approve_form}
{amend_form}{withdraw_form}</div>""")
    return vo_blocks
