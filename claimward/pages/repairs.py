"""Loss/damage repair register page (SPD GCC 56.1)."""

from __future__ import annotations

from ..store_repairs import ENTRY_FIELDS, repair_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

SUBJECT_LABELS = {
    "works": "the Works",
    "materials": "Materials to be incorporated",
}
CAUSE_LABELS = {
    "contractor": "Contractor's acts or omissions",
    "other": "other named cause",
}


class RepairsMixin(PageHost):
    def repairs_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        repairs = self.store.list_repairs(contract_id)
        totals = self.store.repair_totals(contract_id)
        cost_rows = "".join(
            f"<tr><td>{esc(CAUSE_LABELS.get(cause, cause))}</td>"
            f"<td>{esc(currency)}</td><td class='num'>{esc(amount)}</td></tr>"
            for (cause, currency), amount in sorted(totals["remedied_cost"].items())
        )
        blocks = []
        for repair in repairs:
            standing = repair_standing(repair)
            if repair["remedy_date"]:
                remedy_text = (
                    f"Remedied: {esc(repair['remedy_date'])} | "
                    f"Cost: <strong>{esc(repair['repair_cost'])} "
                    f"{esc(repair['currency'])}</strong><br>"
                    f"{esc(repair['remedy_description'])}"
                )
                remedy_form = f"""
<form method='post' action='/repairs/{repair["id"]}/withdraw-remedy'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw remedy</button></form>"""
            else:
                remedy_text = "unremedied"
                remedy_form = f"""
<form method='post' action='/repairs/{repair["id"]}/remedy'>
<div class='grid'>
<div><label>Remedy date *</label>
<input name='remedy_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Repair cost ({esc(repair["currency"])}) *</label>
<input name='repair_cost' placeholder='write 0 if none' required></div>
</div>
<label>What was done *</label>
<textarea name='remedy_description' rows='2' required></textarea>
<button class='secondary'>Record remedy</button></form>"""
            action_name = "cancel" if repair["status"] == "standing" else "restore"
            action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
            cause_detail = f" ({esc(repair['cause_detail'])})" if repair["cause_detail"] else ""
            blocks.append(f"""
<div class='card'><h2>Repair {esc(repair["reference"])}</h2>
<p>{esc(SUBJECT_LABELS.get(repair["subject"], repair["subject"]))} |
Occurrence: {esc(repair["occurrence_date"])} |
Cause: {esc(CAUSE_LABELS.get(repair["cause"], repair["cause"]))}{cause_detail} |
Status: <strong>{esc(repair["status"])}</strong><br>
{esc(repair["description"])}<br>
{remedy_text}<br>
Standing: <strong>{esc(standing)}</strong></p>
{remedy_form}
<form method='post' action='/repairs/{repair["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(repair["history"])}</small></p></div>""")
        body = f"""
<h1>Cost of repairs</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Loss or damage to the Works or Materials to be incorporated,
between the Start Date and the end of the Defects Correction
periods, is remedied by the Contractor at the Contractor's
cost if it arises from the Contractor's acts or omissions
(GCC 56.1). Record each loss or damage here: the Works or
materials, and its cause explicitly chosen (the Contractor's
acts or omissions, or another named cause), and when it is
remedied, record the remedy date and its cost in the currency
as written. Costs are totalled by cause and by currency
separately: another cause is not charged to the Contractor,
and currencies are neither mixed nor converted.
Source: World Bank SPD Small Works GCC 56.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals (standing)</h2>
<table><tr><th>Standing entries</th>
<th>Unremedied</th>
<th>Of which Contractor's cost</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["unremedied"]}</td>
<td class='num'>{totals["contractor_unremedied"]}</td></tr>
</table>
<table><tr><th>Remedied cost by cause</th>
<th>Currency</th><th>Amount</th></tr>
{cost_rows or "<tr><td colspan='3'>no remedy recorded yet.</td></tr>"}
</table></div>
{"".join(blocks) or "<p>no loss/damage recorded yet.</p>"}
<div class='card'><h2>New loss / damage</h2>
<form method='post' action='/contracts/{contract_id}/repairs'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Subject *</label>
<select name='subject' required>
<option value=''>choose</option>
<option value='works'>the Works</option>
<option value='materials'>Materials</option>
</select></div>
<div><label>Occurrence date *</label>
<input name='occurrence_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Cause *</label>
<select name='cause' required>
<option value=''>choose</option>
<option value='contractor'>Contractor's acts/omissions</option>
<option value='other'>other named cause</option>
</select></div>
<div><label>Other cause in writing</label>
<input name='cause_detail'></div>
<div><label>Repair-cost currency *</label>
<input name='currency' required></div>
</div>
<label>Loss / damage description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record</button></form></div>"""
        return page("Cost of repairs", body)

    def create_repair(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_repair(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/repairs")
        self.store.audit(contract_id, "repair", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/repairs")

    def repair_action(self, repair_id: int, form: Form, action: str) -> Response:
        row = self.store.get_repair(repair_id)
        if not row:
            return error_page(["repair not found"], status=404)
        try:
            if action == "remedy":
                fields = {k: _first(form, k) for k in ("remedy_date", "repair_cost", "remedy_description")}
                self.store.record_repair_remedy(repair_id, fields)
            elif action == "withdraw-remedy":
                self.store.withdraw_repair_remedy(repair_id, _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_repair_status(repair_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown repair action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/repairs")
        self.store.audit(row["contract_id"], f"repair_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/repairs")
