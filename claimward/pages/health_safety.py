"""Health and safety register page (SPD GCC 18.1-18.2)."""

from __future__ import annotations

from typing import Any

from ..store_health_safety import DUTIES, ENTRY_FIELDS, KINDS, health_safety_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page


class HealthSafetyMixin(PageHost):
    def health_safety_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "health-safety", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_health_safety(contract_id)
        totals = self.store.health_safety_totals(contract_id, as_of.isoformat() if as_of else None)
        if as_of is None:
            as_of_note = (
                "<p>Choose an as_of date to judge overdue open duties and "
                "reports; without one no overdue judgement is made.</p>"
            )
            overdue = "—"
        else:
            as_of_note = f"<p>judged at {as_of.isoformat()}.</p>"
            overdue = str(totals["overdue"])
        blocks = [self._health_safety_block(row) for row in rows]
        duty_options = "".join(f"<option value='{code}'>{esc(label)}</option>" for code, label in DUTIES.items())
        body = f"""
<h1>Health and safety</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor is responsible for the safety of all activities
on the Site (GCC 18.1), and has the health and safety duties
(a)-(l) in GCC 18.2: complying with the regulations, laws and
contract clauses, taking care of those entitled to be on the
Site, clearing the Site of unnecessary obstructions, providing
fences, lighting, safe access and guarding until the completion
certificate, training workers and keeping training records,
involving workers and providing protective equipment at no cost
to them, putting in place procedures for reporting unsafe
conditions and withdrawing from serious imminent danger, not
requiring anyone who withdrew to return before necessary
remedial action and not retaliating against them, cooperating
when others work on or next to the Site, and a system of regular
review (at least every six months) of health and safety
performance and the working environment. Under GCC 16.2 the
Contractor submits to the Project Manager for approval a health
and safety manual prepared for the Works and the Site. Record
each entry with its kind chosen explicitly with no default: a
manual, or a duty by its letter, or an unsafe-condition report
with an explicit choice of whether the person withdrew or not.
Source: World Bank SPD Small Works GCC 18.1-18.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/health-safety'>
<label>As of</label>
<input name='as_of' placeholder='YYYY-MM-DD or DD/MM/YYYY'>
<button class='secondary'>Judge at date</button></form>
<table><tr><th>Standing</th><th>Manuals</th>
<th>Approved</th><th>Awaiting approval</th>
<th>Duties</th><th>Done</th>
<th>Open</th><th>Unsafe reports</th>
<th>Unsafe open</th><th>Workers away</th>
<th>Returned</th><th>Overdue</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["manuals"]}</td>
<td class='num'>{totals["manuals_approved"]}</td>
<td class='num'>{totals["manuals_awaiting_approval"]}</td>
<td class='num'>{totals["duties"]}</td>
<td class='num'>{totals["duties_done"]}</td>
<td class='num'>{totals["duties_open"]}</td>
<td class='num'>{totals["unsafe_reports"]}</td>
<td class='num'>{totals["unsafe_open"]}</td>
<td class='num'>{totals["workers_away"]}</td>
<td class='num'>{totals["returned"]}</td>
<td class='num'>{overdue}</td></tr></table></div>
{"".join(blocks) or "<p>no entries yet.</p>"}
<div class='card'><h2>New entry</h2>
<form method='post' action='/contracts/{contract_id}/health-safety'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>
<option value='manual'>manual</option>
<option value='duty'>GCC 18.2 — duty</option>
<option value='unsafe_report'>unsafe report</option>
</select></div>
<div><label>Duty letter (duty only)</label>
<select name='duty_code'>
<option value=''>choose</option>
{duty_options}
</select></div>
<div><label>Removed themselves (unsafe only)</label>
<select name='worker_removed'>
<option value=''>choose</option>
<option value='yes'>yes</option>
<option value='no'>no</option>
</select></div>
<div><label>Place *</label><input name='place' required></div>
<div><label>Recorded/submitted *</label>
<input name='recorded_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Due date</label>
<input name='due_date' placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
<div><label>Responsible person *</label>
<input name='responsible_person' required></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record entry</button></form></div>"""
        return page("Health and safety", body)

    def _health_safety_block(self, row: dict[str, Any]) -> str:
        forms = []
        if row["kind"] == "manual":
            if row["approval_date"]:
                forms.append(f"""
<form method='post' action='/health-safety/{row["id"]}/withdraw-approval'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw approval</button></form>""")
            else:
                forms.append(f"""
<form method='post' action='/health-safety/{row["id"]}/approve-manual'>
<div class='grid'>
<div><label>PM approval date *</label>
<input name='approval_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Approval reference *</label>
<input name='approval_reference' required></div>
</div>
<button class='secondary'>Record manual approval</button></form>""")
        else:
            if row["returned_date"]:
                forms.append(f"""
<form method='post' action='/health-safety/{row["id"]}/withdraw-return'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw return</button></form>""")
            elif row["completed_date"]:
                if row["kind"] == "unsafe_report" and row["worker_removed"] == "yes":
                    forms.append(f"""
<form method='post' action='/health-safety/{row["id"]}/record-return'>
<div><label>Returned date *</label>
<input name='returned_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<button class='secondary'>Record return</button></form>""")
                forms.append(f"""
<form method='post' action='/health-safety/{row["id"]}/withdraw-completion'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw completion</button></form>""")
            else:
                forms.append(f"""
<form method='post' action='/health-safety/{row["id"]}/complete'>
<div class='grid'>
<div><label>Completed date *</label>
<input name='completed_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Completed by *</label><input name='completed_by' required></div>
</div>
<button class='secondary'>Record completion</button></form>""")
        if not (row["approval_date"] or row["completed_date"] or row["returned_date"]):
            forms.append(f"""
<form method='post' action='/health-safety/{row["id"]}/correct'>
<div class='grid'>
<div><label>Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>Place *</label>
<input name='place' value='{esc(row["place"])}' required></div>
<div><label>Responsible *</label>
<input name='responsible_person' value='{esc(row["responsible_person"])}' required></div>
<div><label>Due date</label>
<input name='due_date' value='{esc(row["due_date"] or "")}'></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct entry</button></form>""")
        duty = f" | {esc(DUTIES[row['duty_code']])}" if row["duty_code"] else ""
        removed = f" | removed themselves: {esc(row['worker_removed'])}" if row["worker_removed"] else ""
        due = f" | due {esc(row['due_date'])}" if row["due_date"] else ""
        return f"""
<div class='card'><h2>Entry {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["kind"]])}{duty}{removed} |
{esc(row["place"])} | recorded {esc(row["recorded_date"])}{due}<br>
{esc(row["description"])}<br>
Responsible: {esc(row["responsible_person"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(health_safety_standing(row))}</strong></p>
{entry_card_tail("health-safety", row, forms, "Cancel entry", "Restore entry")}"""

    def create_health_safety(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_health_safety(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/health-safety")
        self.store.audit(contract_id, "health_safety", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/health-safety")

    def health_safety_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_health_safety(entry_id)
        if not row:
            return error_page(["health and safety entry not found"], status=404)
        try:
            if action == "approve-manual":
                fields = {k: _first(form, k) for k in ("approval_date", "approval_reference")}
                self.store.approve_health_safety_manual(entry_id, fields)
            elif action == "withdraw-approval":
                self.store.withdraw_health_safety_approval(entry_id, _first(form, "reason"))
            elif action == "complete":
                fields = {k: _first(form, k) for k in ("completed_date", "completed_by")}
                self.store.complete_health_safety(entry_id, fields)
            elif action == "withdraw-completion":
                self.store.withdraw_health_safety_completion(entry_id, _first(form, "reason"))
            elif action == "record-return":
                fields = {"returned_date": _first(form, "returned_date")}
                self.store.record_health_safety_return(entry_id, fields)
            elif action == "withdraw-return":
                self.store.withdraw_health_safety_return(entry_id, _first(form, "reason"))
            elif action == "correct":
                fields = {
                    k: _first(form, k) for k in ("description", "place", "responsible_person", "due_date", "reason")
                }
                self.store.correct_health_safety(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_health_safety_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown health and safety action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/health-safety")
        self.store.audit(row["contract_id"], f"health_safety_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/health-safety")
