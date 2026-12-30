"""Incident & allegation notification register page (SPD GCC 30.5)."""

from __future__ import annotations

from typing import Any

from ..store_incident_notifications import (
    CATEGORIES,
    ENTRY_FIELDS,
    KINDS,
    PLACES,
    SEA_TYPES,
    notification_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _date_inputs() -> str:
    return """
<div><label>PM informed date</label>
<input name='notified_date' type='date'></div>
<div><label>Full details agreed due</label>
<input name='full_details_due' type='date'></div>
<div><label>Full details supplied date</label>
<input name='full_details_date' type='date'></div>"""


class IncidentNotificationsMixin(PageHost):
    def incident_notifications_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        as_of = str(query.get("as_of") or "").strip()
        rows = self.store.list_incident_notifications(contract_id)
        totals = self.store.incident_notification_totals(contract_id)
        blocks = [self._notification_block(row, as_of) for row in rows]
        body = f"""
<h1>Incident &amp; allegation notifications</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Apart from progress reports, the Contractor shall inform
the Project Manager immediately of any allegation, incident
or accident in the Site which has or may have a significant
adverse effect on the environment, affected communities, the
public, or the personnel of the Employer, the Project
Manager or the Contractor, including death or serious injury,
damage to private property, cybersecurity incidents and
SEA/SH allegations, and also those on the premises of a
subcontractor or supplier. Full details are within the
period agreed with the Project Manager. Immediately, with no
invented number of days: delay is shown as a fact, and
lateness for the details is judged only by a chosen as-of
date. SEA/SH data is confidential.
Source: World Bank SPD Small Works GCC 30.5
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall inform the Project Manager immediately of
any allegation, incident or accident in the Site which has or is
likely to have a significant adverse effect...)</p>
<form method='get' action='/contracts/{contract_id}/incident-notifications'>
<label>As-of date</label>
<input name='as_of' type='date' value='{esc(as_of)}'>
<button class='secondary'>Show</button></form>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Allegation</th>
<th>Incident</th><th>Accident</th>
<th>Notified</th><th>Not yet notified</th>
<th>Full details supplied</th>
<th>Full details awaiting</th><th>SEA/SH</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["allegation"]}</td>
<td class='num'>{totals["incident"]}</td>
<td class='num'>{totals["accident"]}</td>
<td class='num'>{totals["notified"]}</td>
<td class='num'>{totals["not_notified"]}</td>
<td class='num'>{totals["full_details_supplied"]}</td>
<td class='num'>{totals["full_details_awaiting"]}</td>
<td class='num'>{totals["sea_sh"]}</td></tr></table></div>
{"".join(blocks) or "<p>no notifications yet.</p>"}
<div class='card'><h2>New notification</h2>
<form method='post' action='/contracts/{contract_id}/incident-notifications'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>{_options(KINDS)}
</select></div>
<div><label>Category *</label>
<select name='category' required>
<option value=''>choose</option>{_options(CATEGORIES)}
</select></div>
<div><label>Other effect name</label>
<input name='other_category'></div>
<div><label>Place *</label>
<select name='place' required>
<option value=''>choose</option>{_options(PLACES)}
</select></div>
<div><label>Premises party</label>
<input name='premises_party'></div>
<div><label>Description *</label><input name='description' required></div>
<div><label>Occurred date *</label>
<input name='occurred_date' type='date' required></div>
<div><label>Awareness date *</label>
<input name='aware_date' type='date' required></div>
{_date_inputs()}
<div><label>SEA/SH type</label>
<select name='sea_type'>
<option value=''>choose</option>{_options(SEA_TYPES)}
</select></div>
<div><label>Gender (SEA/SH)</label><input name='sea_gender'></div>
<div><label>Age (SEA/SH)</label><input name='sea_age'></div>
</div>
<button>Record notification</button></form></div>"""
        return page("Incident & allegation notifications", body)

    def _notification_block(self, row: dict[str, Any], as_of: str) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        sea = ""
        if row["category"] == "sea_sh":
            sea = (
                f"<br>SEA/SH (confidential): {esc(SEA_TYPES[row['sea_type']])} | "
                f"{esc(row['sea_gender'])} | age {esc(row['sea_age'])}"
            )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(KINDS[row["kind"]])}</h2>
<p>{esc(CATEGORIES[row["category"]])} {esc(row["other_category"])} |
{esc(PLACES[row["place"]])} {esc(row["premises_party"])}<br>
{esc(row["description"])}<br>
Occurred: {esc(row["occurred_date"])} | Aware:
{esc(row["aware_date"])} | Notified:
{esc(row["notified_date"] or "not yet notified")}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(notification_standing(row, as_of))}</strong>{sea}</p>
<form method='post' action='/incident-notifications/{row["id"]}/correct'>
<div class='grid'>
{_date_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct dates</button></form>
<form method='post' action='/incident-notifications/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_incident_notification(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_incident_notification(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/incident-notifications")
        self.store.audit(contract_id, "incident_notification", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/incident-notifications")

    def incident_notification_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_incident_notification(entry_id)
        if not row:
            return error_page(["incident notification entry not found"], status=404)
        try:
            if action == "correct":
                fields = {
                    k: _first(form, k) for k in ("notified_date", "full_details_due", "full_details_date", "reason")
                }
                self.store.correct_incident_notification(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_incident_notification_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown incident notification action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/incident-notifications")
        self.store.audit(row["contract_id"], f"incident_notification_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/incident-notifications")
