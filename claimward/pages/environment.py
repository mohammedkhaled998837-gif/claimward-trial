"""Environment protection register page (SPD GCC 18.3)."""

from __future__ import annotations

from typing import Any

from ..store_environment import ENTRY_FIELDS, KINDS, LIMIT_BASES, LOCATIONS, environment_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page


class EnvironmentMixin(PageHost):
    def environment_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "environment", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_environment(contract_id)
        totals = self.store.environment_totals(contract_id, as_of.isoformat() if as_of else None)
        if as_of is None:
            as_of_note = (
                "<p>Choose an as_of date to judge overdue agreed remedies; "
                "without one no overdue judgement is made.</p>"
            )
            overdue = "—"
        else:
            as_of_note = f"<p>judged at {as_of.isoformat()}.</p>"
            overdue = str(totals["overdue"])
        blocks = [self._environment_block(row) for row in rows]
        body = f"""
<h1>Environment protection</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor takes all necessary measures to protect the
environment on and off the Site, and to limit damage and
nuisance to people and property from pollution, noise and the
results of its work; emissions, surface discharge, effluent and
any other pollutants must not exceed the values in the
Specification or the values in the applicable laws. If damage to
the environment or property or nuisance to people occurs on or
off the Site, the Contractor agrees with the Project Manager the
appropriate measures and the period to remedy the affected
environment to restore it to its former condition as far as
possible, and implements the remedy at its own cost to the
satisfaction of the Project Manager (GCC 18.3). Record each
entry with its kind and location chosen explicitly with no
default; a measurement is recorded in full (the measured value,
the limit, the unit and the basis of the limit) or left entirely
empty meaning not measured, and no limit is invented.
Source: World Bank SPD Small Works GCC 18.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/environment'>
<label>As of</label>
<input name='as_of' placeholder='YYYY-MM-DD or DD/MM/YYYY'>
<button class='secondary'>Judge at date</button></form>
<table><tr><th>Standing</th><th>On Site</th>
<th>Off Site</th><th>Exceedances</th>
<th>Within limit</th><th>Not measured</th>
<th>Awaiting agreement</th>
<th>Remedy agreed</th><th>Remedy done</th>
<th>Overdue</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["on_site"]}</td>
<td class='num'>{totals["off_site"]}</td>
<td class='num'>{totals["exceedances"]}</td>
<td class='num'>{totals["within_limit"]}</td>
<td class='num'>{totals["not_measured"]}</td>
<td class='num'>{totals["awaiting_agreement"]}</td>
<td class='num'>{totals["remedy_agreed"]}</td>
<td class='num'>{totals["remedy_done"]}</td>
<td class='num'>{overdue}</td></tr></table></div>
{"".join(blocks) or "<p>no entries yet.</p>"}
<div class='card'><h2>New entry</h2>
<form method='post' action='/contracts/{contract_id}/environment'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>
<option value='emission'>emission</option>
<option value='surface_discharge'>surface discharge</option>
<option value='effluent'>effluent</option>
<option value='other_pollutant'>other pollutant</option>
<option value='damage_nuisance'>damage or nuisance</option>
</select></div>
<div><label>Location *</label>
<select name='location' required>
<option value=''>choose</option>
<option value='on_site'>on Site</option>
<option value='off_site'>off Site</option>
</select></div>
<div><label>Observed *</label>
<input name='observed_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Measured value</label><input name='measured_value'></div>
<div><label>Limit value</label><input name='limit_value'></div>
<div><label>Unit</label><input name='unit'></div>
<div><label>Limit basis</label>
<select name='limit_basis'>
<option value=''>choose</option>
<option value='specification'>Specification</option>
<option value='applicable_law'>applicable law</option>
</select></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record entry</button></form></div>"""
        return page("Environment protection", body)

    def _environment_block(self, row: dict[str, Any]) -> str:
        forms = []
        if row["remedy_date"]:
            forms.append(f"""
<form method='post' action='/environment/{row["id"]}/withdraw-completion'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw completion</button></form>""")
        elif row["agreed_actions"]:
            forms.append(f"""
<form method='post' action='/environment/{row["id"]}/complete-remedy'>
<div class='grid'>
<div><label>Remedy date *</label>
<input name='remedy_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>PM satisfied *</label>
<select name='pm_satisfied' required>
<option value=''>choose</option>
<option value='yes'>yes, to PM satisfaction</option>
<option value='no'>no</option>
</select></div></div>
<button class='secondary'>Record remedy implemented</button></form>
<form method='post' action='/environment/{row["id"]}/withdraw-agreement'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw agreement</button></form>""")
        else:
            forms.append(f"""
<form method='post' action='/environment/{row["id"]}/agree-remedy'>
<div class='grid'>
<div><label>Agreed actions *</label>
<input name='agreed_actions' required></div>
<div><label>Remedy due *</label>
<input name='remedy_due_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
</div>
<button class='secondary'>Record remedy agreement</button></form>
<form method='post' action='/environment/{row["id"]}/correct'>
<div class='grid'>
<div><label>Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>Measured</label>
<input name='measured_value' value='{esc(row["measured_value"] or "")}'></div>
<div><label>Limit</label>
<input name='limit_value' value='{esc(row["limit_value"] or "")}'></div>
<div><label>Unit</label>
<input name='unit' value='{esc(row["unit"] or "")}'></div>
<div><label>Limit basis</label>
<select name='limit_basis'>
<option value=''>choose</option>
<option value='specification'>Specification</option>
<option value='applicable_law'>applicable law</option>
</select></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct entry</button></form>""")
        measurement = (
            f"{esc(row['measured_value'])} {esc(row['unit'])} / limit "
            f"{esc(row['limit_value'])} {esc(row['unit'])} "
            f"({esc(LIMIT_BASES[row['limit_basis']])})"
            if row["measured_value"] is not None
            else "not measured"
        )
        return f"""
<div class='card'><h2>Entry {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["kind"]])} | {esc(LOCATIONS[row["location"]])} |
observed {esc(row["observed_date"])}<br>
{esc(row["description"])}<br>
Measurement: <strong>{measurement}</strong><br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(environment_standing(row))}</strong></p>
{entry_card_tail("environment", row, forms, "Cancel entry", "Restore entry")}"""

    def create_environment(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_environment(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/environment")
        self.store.audit(contract_id, "environment", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/environment")

    def environment_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_environment(entry_id)
        if not row:
            return error_page(["environment entry not found"], status=404)
        try:
            if action == "agree-remedy":
                fields = {k: _first(form, k) for k in ("agreed_actions", "remedy_due_date")}
                self.store.agree_environment_remedy(entry_id, fields)
            elif action == "complete-remedy":
                fields = {k: _first(form, k) for k in ("remedy_date", "pm_satisfied")}
                self.store.complete_environment_remedy(entry_id, fields)
            elif action == "withdraw-agreement":
                self.store.withdraw_environment_agreement(entry_id, _first(form, "reason"))
            elif action == "withdraw-completion":
                self.store.withdraw_environment_completion(entry_id, _first(form, "reason"))
            elif action == "correct":
                fields = {
                    k: _first(form, k)
                    for k in ("description", "measured_value", "limit_value", "unit", "limit_basis", "reason")
                }
                self.store.correct_environment(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_environment_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown environment action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/environment")
        self.store.audit(row["contract_id"], f"environment_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/environment")
