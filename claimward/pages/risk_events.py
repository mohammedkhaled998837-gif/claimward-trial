"""Risk events register page (SPD GCC 11-12)."""

from __future__ import annotations

from typing import Any

from ..store_risk_events import CAUSES, ENTRY_FIELDS, SUBJECTS, risk_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class RiskEventsMixin(PageHost):
    def risk_events_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_risk_events(contract_id)
        totals = self.store.risk_event_totals(contract_id)
        currency_rows = "".join(
            f"<tr><td>{esc(cur)}</td><td class='num'>{esc(vals['employer'])}</td>"
            f"<td class='num'>{esc(vals['contractor'])}</td></tr>"
            for cur, vals in sorted(totals["currencies"].items())
        )
        blocks = [self._risk_block(row) for row in rows]
        body = f"""
<h1>Risk events</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Employer bears the risks the contract states are Employer
risks, and the Contractor bears those the contract states are
Contractor risks (GCC 10.1). From the Start Date to the Defects
Liability Certificate, the Employer risks (GCC 11.1) are:
(a) injury or death, or loss of or damage to property — other
than the Works, Plant, Materials and Equipment — caused by the
unavoidable use of the Site or by the Employer's negligence or
breach; (b) damage to the Works, Plant, Materials and Equipment
caused by the Employer's fault or design, or by war or
radioactive contamination. From the Completion Date to the
Defects Liability Certificate, loss of or damage to the Works,
Plant and Materials is an Employer risk (GCC 11.2), except
where it is caused by a defect existing at Completion, by an
event before Completion that was not an Employer risk, or by
the Contractor's activities after Completion. Anything that is
not an Employer risk is a Contractor risk (GCC 12.1). Record
each event with its subject and cause explicitly chosen, its
date, the Start Date, and the Completion Date and Defects
Liability Certificate date if known, and the estimated cost in
its named currency; the allocation is calculated and named by
its clause, an event before the Start Date or after the Defects
Liability Certificate is outside the stated periods and is not
attributed to anyone, and rectification is a fact recorded once
with its date and actual cost.
Source: World Bank SPD Small Works GCC 10.1, 11.1, 11.2, 12.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Employer</th>
<th>Contractor</th><th>Outside period</th>
<th>Rectified</th>
<th>Awaiting rectification</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["employer"]}</td>
<td class='num'>{totals["contractor"]}</td>
<td class='num'>{totals["outside_period"]}</td>
<td class='num'>{totals["rectified"]}</td>
<td class='num'>{totals["awaiting_rectification"]}</td></tr></table>
<table><tr><th>Currency</th>
<th>Employer estimated</th>
<th>Contractor estimated</th></tr>{currency_rows}</table></div>
{"".join(blocks) or "<p>no risk events yet.</p>"}
<div class='card'><h2>New risk event</h2>
<form method='post' action='/contracts/{contract_id}/risk-events'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Subject *</label>
<select name='subject' required>
<option value=''>choose</option>{_options(SUBJECTS)}
</select></div>
<div><label>Cause *</label>
<select name='cause' required>
<option value=''>choose</option>{_options(CAUSES)}
</select></div>
<div><label>Event date *</label>
<input name='event_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Start Date *</label>
<input name='start_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Completion Date</label>
<input name='completion_date' placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
<div><label>Defects Liability Certificate</label>
<input name='defects_liability_certificate_date' placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
<div><label>Estimated cost *</label>
<input name='estimated_cost' required></div>
<div><label>Currency *</label><input name='currency' required></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record risk event</button></form></div>"""
        return page("Risk events", body)

    def _risk_block(self, row: dict[str, Any]) -> str:
        standing = risk_standing(row)
        forms = []
        if row["rectified_date"]:
            forms.append(f"""
<form method='post' action='/risk-events/{row["id"]}/withdraw-rectification'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw rectification</button></form>""")
        else:
            forms.append(f"""
<form method='post' action='/risk-events/{row["id"]}/rectify'>
<div class='grid'>
<div><label>Rectified *</label>
<input name='rectified_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Actual cost *</label>
<input name='actual_cost' required></div>
</div>
<button class='secondary'>Record rectification</button></form>""")
        forms.append(f"""
<form method='post' action='/risk-events/{row["id"]}/correct'>
<div class='grid'>
<div><label>Estimated cost *</label>
<input name='estimated_cost' value='{esc(row["estimated_cost"])}' required></div>
<div><label>Currency *</label>
<input name='currency' value='{esc(row["currency"])}' required></div>
<div><label>Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct estimate &amp; description</button></form>""")
        completion = row["completion_date"] or "not yet"
        dlc = row["defects_liability_certificate_date"] or "not yet issued"
        return f"""
<div class='card'><h2>Risk event {esc(row["reference"])}</h2>
<p>{esc(SUBJECTS[row["subject"]])} | {esc(CAUSES[row["cause"]])}<br>
Event: {esc(row["event_date"])} |
Start: {esc(row["start_date"])} |
Completion: {esc(completion)} |
DLC: {esc(dlc)}<br>
Estimated: {esc(row["estimated_cost"])} {esc(row["currency"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Description: {esc(row["description"])}<br>
Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("risk-events", row, forms, "Cancel entry", "Restore entry")}"""

    def create_risk_event(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_risk_event(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/risk-events")
        self.store.audit(contract_id, "risk_event", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/risk-events")

    def risk_event_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_risk_event(entry_id)
        if not row:
            return error_page(["risk event entry not found"], status=404)
        try:
            if action == "rectify":
                fields = {k: _first(form, k) for k in ("rectified_date", "actual_cost")}
                self.store.record_risk_rectification(entry_id, fields)
            elif action == "withdraw-rectification":
                self.store.withdraw_risk_rectification(entry_id, _first(form, "reason"))
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("estimated_cost", "currency", "description", "reason")}
                self.store.correct_risk_event(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_risk_event_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown risk event action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/risk-events")
        self.store.audit(row["contract_id"], f"risk_event_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/risk-events")
