"""Archaeological and geological findings register page (SPD GCC 19.1)."""

from __future__ import annotations

from typing import Any

from ..store_site_findings import ENTRY_FIELDS, KINDS, site_finding_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_ACTIONS = {
    "notify": ("notification", ("notification_date",)),
    "instruct": ("instruction", ("instruction_date", "instruction_reference")),
    "custody": ("custody", ("custody_date", "custody_reference")),
    "withdraw-notification": ("notification", ()),
    "withdraw-instruction": ("instruction", ()),
    "withdraw-custody": ("custody", ()),
}


class SiteFindingsMixin(PageHost):
    def site_findings_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "site-findings", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_site_findings(contract_id)
        totals = self.store.site_finding_totals(contract_id)
        if as_of is None:
            as_of_note = (
                "<p>Choose an as_of date "
                "to count notification waiting days; without one, awaiting "
                "is named with no day count.</p>"
            )
        else:
            as_of_note = f"<p>waiting days counted at {as_of.isoformat()}.</p>"
        blocks = []
        for row in rows:
            standing = site_finding_standing(row, as_of)
            fenced_text = "area fenced off" if row["fenced"] == "yes" else "not fenced"
            facts = []
            forms = []
            if row["notification_date"]:
                facts.append(f"PM notified: {esc(row['notification_date'])}")
                forms.append(self._withdraw_form(row, "withdraw-notification", "Withdraw notification"))
            else:
                facts.append("PM not notified yet")
                forms.append(
                    f"""
<form method='post' action='/site-findings/{row["id"]}/notify'>
<label>Notification date *</label>
<input name='notification_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required>
<button class='secondary'>Record notification</button></form>"""
                )
            if row["instruction_date"]:
                facts.append(f"PM instruction: {esc(row['instruction_date'])} by {esc(row['instruction_reference'])}")
                forms.append(self._withdraw_form(row, "withdraw-instruction", "Withdraw instruction"))
            else:
                facts.append("no PM instruction yet")
                forms.append(
                    f"""
<form method='post' action='/site-findings/{row["id"]}/instruct'>
<div class='grid'>
<div><label>Instruction date *</label>
<input name='instruction_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Instruction reference *</label>
<input name='instruction_reference' required></div>
</div>
<button class='secondary'>Record instruction</button></form>"""
                )
            if row["custody_date"]:
                facts.append(f"Employer custody: {esc(row['custody_date'])} by {esc(row['custody_reference'])}")
                forms.append(self._withdraw_form(row, "withdraw-custody", "Withdraw custody"))
            else:
                facts.append("not in Employer custody yet")
                forms.append(
                    f"""
<form method='post' action='/site-findings/{row["id"]}/custody'>
<div class='grid'>
<div><label>Custody date *</label>
<input name='custody_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Custody reference *</label>
<input name='custody_reference' required></div>
</div>
<button class='secondary'>Record custody</button></form>"""
                )
            action_name = "cancel" if row["status"] == "standing" else "restore"
            action_label = "Cancel finding" if action_name == "cancel" else "Restore finding"
            blocks.append(f"""
<div class='card'><h2>Finding {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["kind"]])} |
Discovered: {esc(row["discovery_date"])} |
{fenced_text} |
Status: <strong>{esc(row["status"])}</strong><br>
{esc(row["description"])}<br>
{"<br>".join(facts)}<br>
Standing: <strong>{esc(standing)}</strong></p>
{"".join(forms)}
<form method='post' action='/site-findings/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>""")
        body = f"""
<h1>Archaeological &amp; geological findings</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Fossils, coins, antiquities, structures and any remains or items
of geological, archaeological, historical, architectural or religious
importance found on the Site are placed in the Employer's care and
custody; the Contractor takes reasonable precautions, including
fencing off the area, notifies the Project Manager as soon as
practicable after the discovery, and carries out the Project
Manager's instructions (GCC 19.1). Record each finding here with its
explicitly chosen kind and whether the area is fenced off, then the
notification, instruction and custody when they happen; a finding not
yet notified shows as awaiting PM notification, and its waiting days
are counted only at an as-of date you choose.
Source: World Bank SPD Small Works GCC 19.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Findings are placed under the Employer's care and custody; the
Contractor fences off the area, notifies the Project Manager as
soon as practicable, and carries out the PM's instructions.)</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/site-findings'>
<label>As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>Show at date</button></form>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Awaiting notification</th>
<th>Awaiting instruction</th><th>Awaiting custody</th>
<th>In custody</th><th>Not fenced</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["awaiting_notification"]}</td>
<td class='num'>{totals["awaiting_instruction"]}</td>
<td class='num'>{totals["awaiting_custody"]}</td>
<td class='num'>{totals["in_custody"]}</td>
<td class='num'>{totals["not_fenced"]}</td></tr></table></div>
{"".join(blocks) or "<p>no site findings yet.</p>"}
<div class='card'><h2>New finding</h2>
<form method='post' action='/contracts/{contract_id}/site-findings'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Discovery date *</label>
<input name='discovery_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>
<option value='fossil'>fossil</option>
<option value='coin_or_antiquity'>coin / antiquity</option>
<option value='structure'>structure</option>
<option value='other_interest'>other interest</option>
</select></div>
<div><label>Area fenced off? *</label>
<select name='fenced' required>
<option value=''>choose</option>
<option value='yes'>yes, fenced</option>
<option value='no'>no, not fenced</option>
</select></div>
</div>
<label>Description &amp; location *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record finding</button></form></div>"""
        return page("Archaeological and geological findings", body)

    @staticmethod
    def _withdraw_form(row: dict[str, Any], action: str, label: str) -> str:
        return f"""
<form method='post' action='/site-findings/{row["id"]}/{action}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{label}</button></form>"""

    def create_site_finding(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_site_finding(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/site-findings")
        self.store.audit(contract_id, "site_finding", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/site-findings")

    def site_finding_action(self, finding_id: int, form: Form, action: str) -> Response:
        row = self.store.get_site_finding(finding_id)
        if not row:
            return error_page(["site finding not found"], status=404)
        try:
            if action in _ACTIONS:
                fact, keys = _ACTIONS[action]
                if keys:
                    fields = {k: _first(form, k) for k in keys}
                    self.store.record_site_finding_fact(finding_id, fact, fields)
                else:
                    self.store.withdraw_site_finding_fact(finding_id, fact, _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_site_finding_status(finding_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown site finding action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/site-findings")
        self.store.audit(row["contract_id"], f"site_finding_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/site-findings")
