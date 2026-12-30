"""Tax adjustment register page (SPD GCC 47.1)."""

from __future__ import annotations

from typing import Any

from ..store_tax_adjustments import ENTRY_FIELDS, KINDS, tax_standing, window_start
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail


class TaxAdjustmentsMixin(PageHost):
    def tax_adjustments_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_tax_adjustments(contract_id)
        totals = self.store.tax_adjustment_totals(contract_id)
        currency_rows = "".join(
            f"<tr><td>{esc(cur)}</td><td class='num'>{esc(vals['eligible'])}</td>"
            f"<td class='num'>{esc(vals['adjusted'])}</td></tr>"
            for cur, vals in sorted(totals["currencies"].items())
        )
        blocks = [self._tax_block(row) for row in rows]
        body = f"""
<h1>Tax adjustments</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Project Manager adjusts the Contract Price if taxes,
duties or other levies changed between the date 28 days
before submission of bids for the Contract and the date of
the last Completion certificate. The adjustment is the change
in the amount of tax payable by the Contractor, provided
those changes are not already reflected in the Contract Price
and are not a result of GCC 49. Record each change here with
its explicitly chosen kind, its date, the bid submission date
and the changed amount in its named currency, and choose
explicitly whether it is already reflected or a GCC 49
result; the window is calculated inclusive of both ends and
is named for each entry, an excluded entry is named with its
exclusion reason and is not adjusted, and the adjustment
itself is an event recorded with its date and reference on
an eligible entry only.
Source: World Bank SPD Small Works GCC 47.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Project Manager adjusts the Contract Price if taxes,
duties or other levies changed between 28 days before bid
submission and the last Completion certificate, by the
change in tax payable, provided not already reflected in
the Contract Price and not a GCC 49 result.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Eligible</th>
<th>Excluded</th><th>Adjusted</th>
<th>Awaiting adjustment</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["eligible"]}</td>
<td class='num'>{totals["excluded"]}</td>
<td class='num'>{totals["adjusted"]}</td>
<td class='num'>{totals["awaiting_adjustment"]}</td></tr></table>
<table><tr><th>Currency</th><th>Eligible</th>
<th>Adjusted</th></tr>{currency_rows}</table></div>
{"".join(blocks) or "<p>no tax changes yet.</p>"}
<div class='card'><h2>New tax change</h2>
<form method='post' action='/contracts/{contract_id}/tax-adjustments'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Levy kind *</label>
<select name='levy_kind' required>
<option value=''>choose</option>
<option value='tax'>tax</option>
<option value='duty'>duty</option>
<option value='other_levy'>other levy</option>
</select></div>
<div><label>Change date *</label>
<input name='change_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Bid submission *</label>
<input name='bid_submission_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Last Completion certificate</label>
<input name='last_completion_certificate_date' placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
<div><label>Amount change *</label>
<input name='amount_change' required></div>
<div><label>Currency *</label><input name='currency' required></div>
<div><label>Already reflected *</label>
<select name='already_reflected' required>
<option value=''>choose</option>
<option value='yes'>yes</option>
<option value='no'>no</option>
</select></div>
<div><label>GCC 49 result *</label>
<select name='price_adjustment_result' required>
<option value=''>choose</option>
<option value='yes'>yes</option>
<option value='no'>no</option>
</select></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record tax change</button></form></div>"""
        return page("Tax adjustments", body)

    def _tax_block(self, row: dict[str, Any]) -> str:
        standing = tax_standing(row)
        forms = []
        if row["adjusted_date"]:
            forms.append(f"""
<form method='post' action='/tax-adjustments/{row["id"]}/withdraw-adjustment'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw adjustment</button></form>""")
        else:
            forms.append(f"""
<form method='post' action='/tax-adjustments/{row["id"]}/adjust'>
<div class='grid'>
<div><label>Adjusted *</label>
<input name='adjusted_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Adjustment reference *</label>
<input name='adjustment_reference' required></div>
</div>
<button class='secondary'>Record PM adjustment</button></form>""")
        forms.append(f"""
<form method='post' action='/tax-adjustments/{row["id"]}/correct'>
<div class='grid'>
<div><label>Amount change *</label>
<input name='amount_change' value='{esc(row["amount_change"])}' required></div>
<div><label>Currency *</label>
<input name='currency' value='{esc(row["currency"])}' required></div>
<div><label>Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct amount &amp; description</button></form>""")
        last = row["last_completion_certificate_date"] or "not yet issued"
        return f"""
<div class='card'><h2>Tax change {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["levy_kind"]])} | {esc(row["amount_change"])} {esc(row["currency"])}<br>
Changed: {esc(row["change_date"])} |
Window: {esc(window_start(row["bid_submission_date"]))}
(28 days before bid submission {esc(row["bid_submission_date"])}) to {esc(last)}<br>
Already reflected: {esc(row["already_reflected"])} |
GCC 49 result: {esc(row["price_adjustment_result"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Description: {esc(row["description"])}<br>
Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("tax-adjustments", row, forms, "Cancel entry", "Restore entry")}"""

    def create_tax_adjustment(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_tax_adjustment(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/tax-adjustments")
        self.store.audit(contract_id, "tax_adjustment", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/tax-adjustments")

    def tax_adjustment_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_tax_adjustment(entry_id)
        if not row:
            return error_page(["tax adjustment entry not found"], status=404)
        try:
            if action == "adjust":
                fields = {k: _first(form, k) for k in ("adjusted_date", "adjustment_reference")}
                self.store.record_tax_adjustment(entry_id, fields)
            elif action == "withdraw-adjustment":
                self.store.withdraw_tax_adjustment(entry_id, _first(form, "reason"))
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("amount_change", "currency", "description", "reason")}
                self.store.correct_tax_adjustment(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_tax_adjustment_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown tax adjustment action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/tax-adjustments")
        self.store.audit(row["contract_id"], f"tax_adjustment_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/tax-adjustments")
