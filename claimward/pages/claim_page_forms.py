"""The action forms under the claim page, by claim status.

Composed into ClaimPageMixin (claim_page.py), which renders the
page itself; the forms post to the claim action routes.
"""

from __future__ import annotations

from ..money import ZERO, fmt, fmt_plain
from .common import PageHost, Row, _encoding_select, _select, esc


class ClaimPageFormsMixin(PageHost):
    def _claim_actions(self, claim: Row, contract: Row, items: list[Row]) -> str:
        claim_id = claim["id"]
        item_options = [("", "— general amount —")] + [
            (str(i["id"]), f"{i['code']} — {i['description']}") for i in items
        ]
        item_select = (
            "<select name='item_id'>"
            + "".join(f"<option value='{esc(v)}'>{esc(label)}</option>" for v, label in item_options)
            + "</select>"
        )
        sheet_item_select = (
            "<select name='item_id' required>"
            + "".join(f"<option value='{i['id']}'>{esc(i['code'])} — {esc(i['description'])}</option>" for i in items)
            + "</select>"
        )

        blocks = []
        if claim["status"] == "draft":
            _, per_item = self.store.previous_position(contract["id"], before_number=claim["number"])
            quantities = self.store.claim_quantities(claim_id)
            values = {}
            for item in items:
                if item["id"] in quantities:
                    prev_qty = per_item.get(item["code"], {}).get("cum_qty", ZERO)
                    values[f"current_{item['id']}"] = str(quantities[item["id"]] - prev_qty)
            missing = self._missing_quantity_codes(claim)
            missing_block = ""
            if missing:
                missing_block = f"""
<div class='warn'>Items whose quantities have not been entered yet: {esc(", ".join(missing))} —
enter their quantities (0 if there was no work this month) or import the
measurements, or confirm at submission that they had no work. Items not yet entered:
{esc(", ".join(missing))}.</div>
<label><input type='checkbox' name='confirm_no_work' value='1'>
I confirm that the blank items ({esc(", ".join(missing))}) had no work
this month — I confirm the blank items had no work this month</label>"""
            prev_delay, prev_ld = self._previous_delay(
                contract["id"], before_number=claim["number"], supersedes_id=claim.get("supersedes_id")
            )
            blocks.append(f"""
<div class='card noprint'><h2>Edit quantities</h2>
<form method='post' action='/claims/{claim_id}/quantities'>
<div class='grid'>
<div><label>Completion certificate date</label>
<input name='completion_certificate_date'
 value='{esc(claim.get("completion_certificate_date") or "")}'
 placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
<div><label>Cumulative delay days</label>
<input name='delay_days' value='{esc(claim["delay_days_cumulative"])}'>
<small>Previously certified: {fmt_plain(prev_delay)} days
(cumulative deducted delay damages {fmt(prev_ld)} {esc(contract["currency"])}) —
previous certified cumulative delay. Any reduction from it is a correction
that returns delay damages already deducted and needs a written reason.
Leave it blank together with the completion certificate for the program
to calculate it from the certificate.</small></div>
<div><label>Acceleration days paid (GCC 52.1)</label>
<input name='acceleration_days_paid' inputmode='numeric'
 value='{esc(claim.get("acceleration_days_paid") or "")}'
 placeholder='Enter 0 if none'></div>
<div><label>Reason for correcting delay days / bonus</label>
<input name='delay_days_reason'
 value='{esc(claim.get("delay_days_reason") or "")}'></div>
<div><label>Manual retention release (manual mode only){
                " *" if contract["retention_release_mode"] == "manual" else ""
            }</label>
<input name='retention_release'{" required" if contract["retention_release_mode"] == "manual" else ""}
 value='{esc(claim["retention_release_manual"])}'></div>
<div><label>Manual advance recovery (manual mode only){
                " *" if contract["advance_recovery_method"] == "manual" else ""
            }</label>
<input name='advance_recovery'{" required" if contract["advance_recovery_method"] == "manual" else ""}
 value='{esc(claim["advance_recovery_manual"])}'></div>
<div><label>Price adjustment amount / index correction</label>
<input name='price_adjustment_manual' inputmode='decimal'
 value='{esc(claim.get("price_adjustment_manual") or "0")}'></div>
<div><label>Reason for the price adjustment amount</label>
<input name='price_adjustment_reason'
 value='{esc(claim.get("price_adjustment_reason") or "")}'></div>
<div><label>Prepared by *</label>
<input name='prepared_by' value='{esc(claim.get("prepared_by") or contract.get("engineer") or "")}'></div>
<div><label>Consultant *</label>
<input name='consultant_name' value='{esc(claim.get("consultant_name") or contract["consultant"])}'></div>
<div><label>Correction reason</label>
<input name='correction_reason' value='{esc(claim.get("correction_reason") or "")}'
 placeholder='Required if a current quantity is negative (GCC 44.6)'></div>
<div><label>Final claim?</label>
{
                _select(
                    "is_final",
                    [("no", "interim"), ("yes", "final"), ("retention_release", "release of remaining retention")],
                    "retention_release" if claim["is_final"] == 2 else "yes" if claim["is_final"] else "no",
                )
            }</div>
</div>
{self._claim_form_fields(contract, per_item, values)}
<button type='submit'>Save quantities</button>
</form>
<h3>Or import measurements (.csv/.xlsx)</h3>
<p><small>Columns: item code, current or cumulative quantity, and optionally
location, dimensions, count, date, and measured-by for measurement sheets.
All errors will be shown at once with line numbers, and a file containing
an error will not change any quantity.</small></p>
<form method='post' enctype='multipart/form-data'
action='/claims/{claim_id}/import-measurements'>
{_encoding_select()}
<label><input type='checkbox' name='confirm_negative' value='1'>
I confirm any negative current quantity as a correction to work
previously certified (GCC 44.6) —
confirm negative current quantities as corrections</label>
<input type='file' name='measurements_file' accept='.csv,.xlsx' required>
<button class='secondary' type='submit'>Import</button>
</form>
<form method='post' action='/claims/{claim_id}/submit'
 style='margin-top:1rem'>
{missing_block}
<label><input type='checkbox' name='confirm_sheet_mismatch' value='1'>
I confirm any difference between the total of an item's measurement
sheets and its current quantity in the claim —
confirm a measurement-sheet total differing from the claimed
current quantity</label>
<label><input type='checkbox' name='confirm_sanity' value='1'>
I confirm that the claim value is correct even if it is more than
10 times the contract value, and that the manual price adjustment
amount is correct even if it is more than the whole revised contract
value — confirm gross over 10x contract value and a manual
price adjustment over the whole revised contract value</label>
<label>Submitted date *</label>
<input name='submitted_date' required
 placeholder='YYYY-MM-DD or DD/MM/YYYY'>
<small>The date the claim was actually submitted, not the date the
button was pressed.
The date the claim was actually submitted, recorded by you.</small>
<button type='submit'>Submit claim and freeze its figures</button>
</form></div>""")
        if claim["status"] in ("draft", "submitted"):
            blocks.append(f"""
<div class='card noprint'><h2>Add measurement sheet</h2>
<form method='post' action='/claims/{claim_id}/measurement-sheets'>
<div class='grid'>
<div><label>Item *</label>{sheet_item_select}</div>
<div><label>Location/axis</label><input name='location'></div>
<div><label>Dimensions</label><input name='dimensions'></div>
<div><label>Count</label><input name='count'></div>
<div><label>Quantity *</label>
<input name='quantity' required inputmode='decimal'></div>
<div><label>Date</label>
<input name='measured_on' placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
<div><label>Measured by</label><input name='measured_by'></div>
<div><label>Notes</label><input name='notes'
 placeholder='Example: includes a quantity re-executed after rejection'></div>
</div>
<label><input type='checkbox' name='confirm_sanity' value='1'>
I confirm the quantity even if dimensions × count does not equal it
(for example, a unit conversion) —
confirm quantity even if dimensions x count differs (e.g. unit conversion)</label>
<button class='secondary' type='submit'>Add sheet</button>
</form></div>""")
        if claim["status"] == "submitted":
            blocks.append(f"""
<div class='card noprint'><h2>Consultant deduction</h2>
<p><small>Record how much was deducted and why. The quantity deducted
from an item will be removed from the certified quantity, and the next
claim will start from the certified quantity, not from the claimed one.</small></p>
<form method='post' action='/claims/{claim_id}/deductions'>
<div class='grid'>
<div><label>Item</label>{item_select}</div>
<div><label>Quantity deducted</label>
<input name='qty_deducted' inputmode='decimal' value='0'></div>
<div><label>Amount deducted</label>
<input name='amount_deducted' inputmode='decimal' value='0'></div>
<div><label>Reason *</label>
<input name='reason' required placeholder='Example: work rejected pending retesting'></div>
</div>
<button class='secondary' type='submit'>Record deduction</button>
</form>
<form method='post' enctype='multipart/form-data'
action='/claims/{claim_id}/deductions' style='margin-top:1rem'>
{_encoding_select()}
<input type='file' name='deductions_file' accept='.csv,.xlsx'>
<button class='secondary' type='submit'>
Import deductions file</button>
</form>
<form method='post' action='/claims/{claim_id}/return'
 style='margin-top:1rem'>
<label>Return date *</label>
<input name='return_date' required placeholder='YYYY-MM-DD or DD/MM/YYYY'>
<label>Return reason *</label>
<input name='return_reason' required
 placeholder='Example: measurement sheets for two items rejected'>
<button class='secondary' type='submit'>Record return for rework</button>
<small>The submitted version will stay preserved as it is, and the
correction will be in a reworked version with the same number. The
submitted version stays preserved; rework is a
new version of the same claim number.</small>
</form>
<form method='post' action='/claims/{claim_id}/unsubmit'
 style='margin-top:1rem'>
<button class='secondary' type='submit'>Withdraw submission to correct it</button>
</form>
<form method='post' action='/claims/{claim_id}/certify'
 style='margin-top:1rem'>
<label>Certificate date *</label>
<input name='certificate_date' required
 placeholder='YYYY-MM-DD or DD/MM/YYYY'>
<small>Payment due is calculated from this recorded date, not from
pressing the button. Payment due is counted from this recorded date,
never from a button press.</small>
<label><input type='checkbox' name='confirm_sanity' value='1'>
I confirm that the manual price adjustment amount is correct even if
it is more than the whole revised contract value — confirm a manual
price adjustment over the whole revised contract value</label>
<label><input type='checkbox' name='confirm_negative_net' value='1'>
I confirm certifying a negative net if the deduction is larger than
the claim — confirm a negative certified net</label>
<label><input type='checkbox' name='confirm_sheet_mismatch' value='1'>
I confirm any difference between the total of an item's measurement
sheets and its current quantity in the claim —
confirm a measurement-sheet total differing from the claimed
current quantity</label>
<label><input type='checkbox' name='confirm_overpaid' value='1'>
I confirm certifying a corrected version whose net is less than what
was paid on the original (the difference is an overpayment owed back)
— confirm certifying a corrected version below what was already paid
(the difference is overpaid, owed back)</label>
<button type='submit'>Certify claim at the certified figures</button>
</form></div>""")
            blocks.append(self._withholding_actions(claim))
        if claim["status"] == "returned":
            blocks.append(f"""
<div class='card noprint'><h2>Returned claim</h2>
<p>Returned on {esc(claim.get("returned_date"))}:
{esc(claim.get("return_reason"))}. This version is preserved as it was
submitted and will not be edited. Create a reworked version, correct
it, and submit it again, or undo the return if it was recorded by
mistake and there is no reworked version yet.</p>
<form method='post' action='/claims/{claim_id}/rework'>
<button type='submit'>Create reworked version</button>
</form>
<form method='post' action='/claims/{claim_id}/undo-return'
 style='margin-top:.6rem'>
<button class='secondary' type='submit'>Undo return recorded by mistake</button>
</form></div>""")
        if claim["status"] == "certified":
            blocks.append(f"""
<div class='ok noprint'>The claim is certified and its figures are frozen.
Reprinting it after later claims will produce the same certification
figures. The next claim starts from the certified figures.
Certified and frozen; the next claim starts from these figures.
<form method='post' action='/claims/{claim_id}/supersede'
 style='margin-top:.6rem'>
<button class='secondary' type='submit'>Issue a corrected version (original preserved)</button>
</form></div>""")
        if claim["status"] == "draft":
            blocks.append(f"""
<div class='card noprint'>
<form method='post' action='/claims/{claim_id}/cancel'>
<button class='secondary' type='submit'>Cancel this draft claim</button>
</form></div>""")
        return "".join(blocks)
