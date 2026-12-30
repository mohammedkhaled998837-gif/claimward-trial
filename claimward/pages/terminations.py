"""Termination register page (SPD GCC 61)."""

from __future__ import annotations

from typing import Any

from ..store_terminations import (
    BREACH_CODES,
    DUTIES,
    ENTRY_FIELDS,
    GROUNDS,
    PARTIES,
    termination_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail


class TerminationsMixin(PageHost):
    def terminations_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_terminations(contract_id)
        totals = self.store.termination_totals(contract_id)
        blocks = [self._termination_block(row) for row in rows]
        body = f"""
<h1>Termination</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Employer or the Contractor may terminate the Contract
if the other party commits a fundamental breach (GCC 61.1),
and the fundamental breaches are listed in GCC 61.2 (a)–(h),
including fraud and corruption (h), for which the Employer
may, after 14 days' written notice, terminate and expel the
Contractor. The Employer may also terminate for convenience
(GCC 61.3). If the Contract is terminated, the Contractor
stops work immediately, makes the Site safe and secure, and
leaves it as soon as reasonably possible (GCC 61.4). A breach
notice for a cause other than those listed goes to the
Project Manager, who decides whether it is fundamental or
not (GCC 61.5). Record every termination notice here: who
sent it, its explicitly chosen ground, and the notice date;
the Project Manager's decision, the termination itself, and
the GCC 61.4 duties are recorded when they happen.
Source: World Bank SPD Small Works GCC 61
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Either party may terminate for the other's fundamental
breach, GCC 61.1-61.2; the Employer may terminate for
convenience, GCC 61.3; on termination the Contractor stops
work immediately, makes the Site safe and secure and
leaves as soon as reasonably possible, GCC 61.4; other
breaches go to the PM to decide, GCC 61.5.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Employer</th>
<th>Contractor</th><th>Convenience</th>
<th>Listed</th><th>Awaiting PM</th>
<th>Terminated</th><th>Duties complete</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["employer"]}</td>
<td class='num'>{totals["contractor"]}</td>
<td class='num'>{totals["convenience"]}</td>
<td class='num'>{totals["listed"]}</td>
<td class='num'>{totals["awaiting_pm"]}</td>
<td class='num'>{totals["terminated"]}</td>
<td class='num'>{totals["duties_complete"]}</td></tr></table></div>
{"".join(blocks) or "<p>no termination notices recorded yet.</p>"}
<div class='card'><h2>New termination notice</h2>
<form method='post' action='/contracts/{contract_id}/terminations'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Terminating party *</label>
<select name='party' required>
<option value=''>choose</option>
<option value='employer'>Employer</option>
<option value='contractor'>Contractor</option>
</select></div>
<div><label>Ground *</label>
<select name='ground' required>
<option value=''>choose</option>
<option value='listed_fundamental'>GCC 61.2 — listed fundamental breach</option>
<option value='other_breach'>GCC 61.5 — other breach</option>
<option value='employer_convenience'>GCC 61.3 — Employer convenience</option>
</select></div>
<div><label>Breach code (GCC 61.2)</label>
<select name='breach_code'>
<option value=''>choose</option>
<option value='a'>(a) contractor stops work 28 days</option>
<option value='b'>(b) PM delay instruction not withdrawn 28 days</option>
<option value='c'>(c) bankruptcy/liquidation</option>
<option value='d'>(d) certified payment unpaid 84 days</option>
<option value='e'>(e) failure to correct a Defect after PM notice</option>
<option value='f'>(f) required Security not maintained</option>
<option value='g'>(g) delay by maximum-LD days (PCC)</option>
<option value='h'>(h) fraud and corruption, 14 days notice</option>
</select></div>
<div><label>Notice date *</label>
<input name='notice_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record</button></form></div>"""
        return page("Termination", body)

    def _termination_block(self, row: dict[str, Any]) -> str:
        standing = termination_standing(row)
        forms = []
        if row["ground"] == "other_breach" and not row["pm_decision"]:
            forms.append(f"""
<form method='post' action='/terminations/{row["id"]}/pm-decide'>
<div class='grid'>
<div><label>PM decision *</label>
<select name='decision' required>
<option value=''>choose</option>
<option value='fundamental'>fundamental</option>
<option value='not_fundamental'>not fundamental</option>
</select></div>
<div><label>Decision date *</label>
<input name='decision_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Decision reference *</label>
<input name='decision_reference' required></div>
</div>
<button class='secondary'>Record PM decision</button></form>""")
        if row["pm_decision"] and not row["termination_date"]:
            forms.append(f"""
<form method='post' action='/terminations/{row["id"]}/withdraw-pm-decision'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw PM decision</button></form>""")
        if not row["termination_date"]:
            forms.append(f"""
<form method='post' action='/terminations/{row["id"]}/terminate'>
<label>Termination date *</label>
<input name='termination_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required>
<button class='secondary'>Record termination</button></form>""")
        else:
            forms.append(f"""
<form method='post' action='/terminations/{row["id"]}/duty'>
<div class='grid'>
<div><label>GCC 61.4 Duty *</label>
<select name='duty' required>
<option value=''>choose</option>
<option value='stopped_work'>stopped work</option>
<option value='site_safe'>site safe and secure</option>
<option value='left_site'>left the Site</option>
</select></div>
<div><label>Date *</label>
<input name='duty_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
</div>
<button class='secondary'>Record duty</button></form>
<form method='post' action='/terminations/{row["id"]}/withdraw-duty'>
<div class='grid'>
<div><label>Duty *</label>
<select name='duty' required>
<option value=''>choose</option>
<option value='stopped_work'>stopped work</option>
<option value='site_safe'>site safe and secure</option>
<option value='left_site'>left the Site</option>
</select></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Withdraw duty</button></form>
<form method='post' action='/terminations/{row["id"]}/withdraw-termination'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw termination</button></form>""")
        forms.append(f"""
<form method='post' action='/terminations/{row["id"]}/correct'>
<div class='grid'>
<div><label>Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct description</button></form>""")
        code = BREACH_CODES[row["breach_code"]] if row["breach_code"] else ""
        duties = " | ".join(
            f"{esc(DUTIES[d])}: {esc(row[col] or '—')}"
            for d, col in (
                ("stopped_work", "stopped_work_date"),
                ("site_safe", "site_safe_date"),
                ("left_site", "left_site_date"),
            )
        )
        return f"""
<div class='card'><h2>Termination {esc(row["reference"])}</h2>
<p>{esc(PARTIES[row["party"]])} | {esc(GROUNDS[row["ground"]])}<br>
{esc(code)}<br>
Notice: {esc(row["notice_date"])} |
Status: <strong>{esc(row["status"])}</strong><br>
Description: {esc(row["description"])}<br>
PM decision: {esc(row["pm_decision"] or "—")}
{esc(row["pm_decision_date"] or "")} {esc(row["pm_decision_reference"] or "")}<br>
Terminated: {esc(row["termination_date"] or "—")}<br>
{duties}<br>
Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("terminations", row, forms, "Cancel entry", "Restore entry")}"""

    def create_termination(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_termination(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/terminations")
        self.store.audit(contract_id, "termination", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/terminations")

    def termination_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_termination(entry_id)
        if not row:
            return error_page(["termination entry not found"], status=404)
        try:
            if action == "pm-decide":
                fields = {k: _first(form, k) for k in ("decision", "decision_date", "decision_reference")}
                self.store.pm_decide_termination(entry_id, fields)
            elif action == "withdraw-pm-decision":
                self.store.withdraw_pm_decision(entry_id, _first(form, "reason"))
            elif action == "terminate":
                self.store.terminate(entry_id, {"termination_date": _first(form, "termination_date")})
            elif action == "withdraw-termination":
                self.store.withdraw_termination(entry_id, _first(form, "reason"))
            elif action == "duty":
                fields = {k: _first(form, k) for k in ("duty", "duty_date")}
                self.store.record_termination_duty(entry_id, fields)
            elif action == "withdraw-duty":
                fields = {k: _first(form, k) for k in ("duty", "reason")}
                self.store.withdraw_termination_duty(entry_id, fields)
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("description", "reason")}
                self.store.correct_termination(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_termination_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown termination action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/terminations")
        self.store.audit(row["contract_id"], f"termination_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/terminations")
