"""Contract detail page handler."""

from __future__ import annotations

from ..money import Rounding, fmt
from .claim_blocks import paid_actually
from .common import (
    PageHost,
    Query,
    Response,
    Row,
    _encoding_select,
    _select,
    _settings_lines,
    error_page,
    esc,
    legacy_mismatch_warning,
    page,
)
from .contract_nav import grouped_links, monthly_links
from .contract_tables import boq_page_count, claims_table, items_table
from .contract_variations import variation_blocks
from .contracts import boq_reconciliation_block


def _unrepaired_forward_vo_warning(variations: list[Row]) -> str:
    """Warn, naming the VO, when an old file's certified record was
    not enough to repair a forward rate change's value on upgrade:
    the stored value was left as it was, never guessed."""
    names = [
        str(vo["number"])
        for vo in variations
        if vo.get("applied")
        and not vo.get("withdrawn")
        and any(
            line.get("rate_change_scope") == "from_now" and line.get("certified_qty_before") is None
            for line in vo.get("lines", [])
        )
    ]
    if not names:
        return ""
    joined = ", ".join(esc(name) for name in names)
    return (
        "<div class='warn'>"
        "Warning: the certified record in this older file is not enough"
        f" to know the quantity certified before variation order {joined},"
        " so its stored value was left unchanged, never guessed —"
        " check it by hand.</div>"
    )


class ContractPageMixin(PageHost):
    def contract_page(self, contract_id: int, query: Query) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rnd = Rounding(contract["rounding_rule"])
        items = self.store.list_items(contract_id)
        boq_total = self.store.boq_total(contract_id, rnd)
        revised = self.store.revised_contract_value(contract)
        claims = self.store.list_claims(contract_id)
        variations = self.store.list_variations(contract_id)
        previous, per_item = self.store.previous_position(contract_id)
        paid = paid_actually(self.store, contract_id)

        notice = ""
        if query.get("imported"):
            notice = f"<div class='ok'>{esc(query['imported'])} BOQ items imported.</div>"
        elif query.get("vo"):
            notice = "<div class='ok'>variation recorded.</div>"

        boq_page_raw = str(query.get("boq_page") or "1").strip()
        pages = boq_page_count(len(items))
        if not boq_page_raw.isdigit() or not 1 <= int(boq_page_raw) <= pages:
            return error_page(
                [f"boq_page must be a whole number from 1 to {pages} for this contract's {len(items):,} BOQ items"],
                f"/contracts/{contract_id}",
            )
        items_html = items_table(contract_id, items, rnd, int(boq_page_raw))
        claims_html = claims_table(claims)
        vo_blocks = variation_blocks(variations, contract)

        body = f"""
<p><a href='/'>← All contracts</a></p>
<h1>{esc(contract["name"])}</h1>
{notice}
{legacy_mismatch_warning(per_item)}
{_unrepaired_forward_vo_warning(variations)}
<div class='card'>
<p>Project: {esc(contract["project"])} | Owner: {esc(contract["owner"])} |
Consultant: {esc(contract["consultant"])} |
Technical-office engineer: {esc(contract.get("engineer") or "—")} |
Country: {esc(contract.get("country") or "not recorded — correct it in contract settings")} |
Currency: {esc(contract["currency"])}<br>
Contract rule set: {esc(contract["rule_set"])}<br>
Original contract amount: <span class='num'>{fmt(contract["contract_amount"])}</span>
| Imported BOQ total: <span class='num'>{fmt(boq_total)}</span>
| Value after approved variation orders:
<span class='num'>{fmt(revised)}</span> {esc(contract["currency"])}
{boq_reconciliation_block(contract, boq_total, sum(1 for i in items if i["source"] == "boq"))}<br>
{_settings_lines(contract, revised)}<br>
Certified cumulative to date:
<span class='num'>{fmt(previous["gross_cum"])}</span> |
Net certified cumulative:
<span class='num'>{fmt(previous["net_paid_cum"])}</span> |
Actually paid: <span class='num'>{fmt(paid)}</span> |
Remaining: <span class='num'>{fmt(previous["net_paid_cum"] - paid)}</span><br>
</p>
</div>
{self._position_block(contract)}
{self._payments_block(contract)}
{monthly_links(contract_id)}
{grouped_links(contract_id)}
<h2>Bill of quantities</h2>
{items_html}
<div class='card noprint'><h2>Import BOQ (.xlsx / .csv)</h2>
<p><small>Columns: code, description, unit, quantity, rate (Arabic or English).
You preview every row and every error with its row number before anything
is saved; a file with errors imports nothing.</small></p>
<form method='post' enctype='multipart/form-data'
action='/contracts/{contract_id}/import-boq'>
{_encoding_select()}
<input type='file' name='boq_file' accept='.xlsx,.csv' required>
<button type='submit'>Preview import</button>
</form></div>
<form method='post' action='/contracts/{contract_id}/reverse-boq'
 class='noprint'>
<button class='secondary' type='submit'>Reverse BOQ import</button>
<small>Works only if there are no claims or variation orders based on it.</small>
</form>
<h2>Payment claims</h2>
{claims_html}
<div class='card noprint'><h2>Check a measurement file before creating a claim</h2>
<p><small>All errors appear at once with their row numbers.
Check a measurement file
against the BOQ before any claim exists; checking records nothing and
creates no claim — import happens inside the draft claim.</small></p>
<form method='post' enctype='multipart/form-data'
action='/contracts/{contract_id}/check-measurements'>
{_encoding_select()}
<input type='file' name='measurements_file' accept='.csv,.xlsx' required>
<button class='secondary' type='submit'>Check measurement file</button>
</form></div>
{self._audit_block(contract_id)}
<form method='post' action='/contracts/{contract_id}/delete' class='noprint'>
<button class='secondary' type='submit'>Delete contract (only before any claim)</button>
</form>
<h2>Variation orders</h2>
{"".join(vo_blocks) or "<p>No variation orders yet.</p>"}
<div class='card noprint'><h2>Import variation order file</h2>
<form method='post' enctype='multipart/form-data'
action='/contracts/{contract_id}/import-variation'>
{_encoding_select()}
<label>VO reused code at a different rate</label>
<select name='vo_resolution'>
<option value=''>— ask me (decision required) —</option>
<option value='additional_qty_boq_rate'>Additional quantity of the existing item at the BOQ rate</option>
<option value='rate_change'>Approved rate change from now on — quantities certified before stay at their old rate</option>
<option value='rate_change_includes_certified'>Approved rate change including quantities certified before — the difference is a named line in the next claim</option>
</select>
<label><input type='checkbox' name='confirm_full_qty_rate_change' value='1'> confirm added qty equals the whole item qty with a rate change</label>
<label><input type='checkbox' name='confirm_sanity' value='1'> confirm VO value over 10x contract amount</label>
<p><small>qty_delta is the increase only; 0 = rate change only.</small></p>
<input type='file' name='variation_file' accept='.csv,.xlsx' required>
<button class='secondary' type='submit'>Import variation order</button>
</form></div>
<div class='card noprint'><h2>New variation order</h2>
<form method='post' action='/contracts/{contract_id}/variations'>
<div class='grid'>
<div><label>VO number *</label>
<input name='number' required></div>
<div><label>Title</label><input name='title'></div>
<div><label>Approved?</label>
{_select("approved", [("yes", "approved"), ("no", "not yet approved")])}</div>
<div><label>Instruction date</label>
<input name='instruction_date' placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
<div><label>Approval date</label>
<input name='approval_date' placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
<div><label>Approval reference</label>
<input name='approval_ref'></div>
</div>
<p><small>Variation order items, one line per item in the format:
<code>code, description, unit, qty_delta, rate</code> — for an existing
item write its code and the quantity change (may be negative;
0 = rate change only), and the rate only if it changed; for a new item
write its description, unit, quantity and rate.
One line per item; existing code + quantity change, or a new
item with description, unit, quantity and rate.</small></p>
<textarea name='lines' rows='5' cols='80' required
placeholder='VO-1, Waterproofing, m2, 250, 180'></textarea>
<label>VO reused code at a different rate</label>
<select name='vo_resolution'>
<option value=''>— ask me (decision required) —</option>
<option value='additional_qty_boq_rate'>Additional quantity of the existing item at the BOQ rate</option>
<option value='rate_change'>Approved rate change from now on — quantities certified before stay at their old rate</option>
<option value='rate_change_includes_certified'>Approved rate change including quantities certified before — the difference is a named line in the next claim</option>
</select>
<label><input type='checkbox' name='confirm_full_qty_rate_change' value='1'> confirm added qty equals the whole item qty with a rate change</label>
<label><input type='checkbox' name='confirm_sanity' value='1'> confirm VO value over 10x contract amount</label>
<p><button type='submit'>Record variation</button></p>
</form></div>"""
        return page(contract["name"], body)
