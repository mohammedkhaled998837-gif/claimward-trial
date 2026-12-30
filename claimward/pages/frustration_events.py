"""Release from performance page (SPD GCC 64.1)."""

from __future__ import annotations

from typing import Any

from ..store_frustration_events import ENTRY_FIELDS, EVENT_KINDS, frustration_standing, payable_total
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_FIELDS = ENTRY_FIELDS


class FrustrationEventsMixin(PageHost):
    def frustration_events_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "frustration-events", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_frustration_events(contract_id)
        totals = self.store.frustration_event_totals(contract_id, as_of.isoformat() if as_of else None)
        if as_of is None:
            as_of_note = (
                "<p>Choose an as_of date to judge how long a certificate "
                "has been awaited; without one no waiting judgement is made.</p>"
            )
        else:
            as_of_note = f"<p>judged at {as_of.isoformat()}.</p>"
        currency_rows = "".join(
            f"<tr><td>{esc(currency)}</td><td class='num'>{amount}</td></tr>"
            for currency, amount in sorted(totals["by_currency"].items())
        )
        blocks = [self._frustration_event_block(row, as_of.isoformat() if as_of else None) for row in rows]
        body = f"""
<h1>Release from performance</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>If the Contract is frustrated by the outbreak of war or any
other event entirely outside the control of the Employer and
the Contractor, the Project Manager certifies that the
Contract is frustrated. The Contractor makes the Site safe
and stops work as quickly as possible after receiving the
certificate, and is paid for all work carried out before
receiving it and any work carried out afterwards to which a
commitment was made (GCC 64.1). The event kind is chosen
explicitly with no default, and "as quickly as possible"
carries no number in the source, so the days after the
certificate are shown and no limit is invented. Source:
World Bank SPD Small Works GCC 64.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(If the Contract is frustrated by the outbreak of war or any
other event entirely outside the control of either party, the
Project Manager shall certify the frustration; the Contractor
shall make the Site safe and stop work as quickly as possible
after receiving the certificate and shall be paid for all work
carried out before receiving it and for any work carried out
afterwards to which a commitment was made, GCC 64.1.)</p>
<div class='card'><h2>Totals</h2>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/frustration-events'>
<label>As of</label>
<input name='as_of' placeholder='YYYY-MM-DD or DD/MM/YYYY'>
<button class='secondary'>Judge at date</button></form>
<p>Standing: <strong>{totals["standing"]}</strong> |
War: <strong>{totals["per_kind"]["war_outbreak"]}</strong> |
Other event:
<strong>{totals["per_kind"]["other_outside_control"]}</strong> |
Certified: <strong>{totals["certified"]}</strong> |
Awaiting certificate:
<strong>{totals["awaiting_certificate"]}</strong> |
Site made safe:
<strong>{totals["site_made_safe"]}</strong> |
Work stopped:
<strong>{totals["work_stopped"]}</strong></p>
<table><tr><th>Currency</th>
<th>Payable (GCC 64.1)</th></tr>
{currency_rows}</table>
<p>currencies are never mixed.</p></div>
{"".join(blocks) or "<p>no frustration events recorded yet.</p>"}
<div class='card'><h2>New event</h2>
<form method='post' action='/contracts/{contract_id}/frustration-events'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Event kind *</label>
<select name='event_kind' required>
<option value=''>choose</option>
<option value='war_outbreak'>Outbreak of war (64.1)</option>
<option value='other_outside_control'>Other event outside both parties' control (64.1)</option>
</select></div>
<div><label>Event date *</label>
<input name='event_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>PM certificate reference</label>
<input name='certificate_reference'></div>
<div><label>Certificate date</label>
<input name='certificate_date' placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
<div><label>Site made safe date</label>
<input name='site_safe_date' placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
<div><label>Work stopped date</label>
<input name='work_stopped_date' placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
<div><label>Currency *</label><input name='currency' required></div>
<div><label>Work before receiving the certificate *</label>
<input name='work_before_certificate' required></div>
<div><label>Committed work afterwards *</label>
<input name='committed_work_after' required></div>
<div><label>Committed work description</label>
<input name='committed_work_description'></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record</button></form></div>"""
        return page("Release from performance", body)

    def _frustration_event_block(self, row: dict[str, Any], as_of: str | None) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>Event {esc(row["reference"])}</h2>
<p>Kind: <strong>{esc(EVENT_KINDS[row["event_kind"]])}</strong><br>
Event: {esc(row["event_date"])} |
Certificate: {esc(row["certificate_reference"] or "—")}
{esc(row["certificate_date"] or "")} |
Status: <strong>{esc(row["status"])}</strong><br>
Work before: {esc(row["work_before_certificate"])}
{esc(row["currency"])} |
Committed after: {esc(row["committed_work_after"])} |
Payable: <strong>{payable_total(row)} {esc(row["currency"])}</strong><br>
{esc(frustration_standing(row, as_of))}<br>
Description: {esc(row["description"])}</p>
<form method='post' action='/frustration-events/{row["id"]}/correct'>
<div class='grid'>
<div><label>Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct description</button></form>
<form method='post' action='/frustration-events/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_frustration_event(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_frustration_event(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/frustration-events")
        self.store.audit(contract_id, "frustration_event", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/frustration-events")

    def frustration_event_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_frustration_event(entry_id)
        if not row:
            return error_page(["frustration event entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("description", "reason")}
                self.store.correct_frustration_event(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_frustration_event_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown frustration event action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/frustration-events")
        self.store.audit(row["contract_id"], f"frustration_event_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/frustration-events")
