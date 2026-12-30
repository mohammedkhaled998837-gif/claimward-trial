"""Site data register page (SPD GCC 14.1)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_site_data import ENTRY_FIELDS, SOURCES, site_data_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page


class SiteDataMixin(PageHost):
    def site_data_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(self.store, contract_id, query, "site-data", parse=True)
        if error is not None:
            return error
        rows = self.store.list_site_data(contract_id)
        totals = self.store.site_data_totals(contract_id, as_of.isoformat() if as_of else None)
        if as_of is None:
            as_of_note = (
                "<p>Choose an as_of date "
                "to count awaiting-examination days; without one, the "
                "received date is named with no day-count judgement.</p>"
            )
        else:
            as_of_note = f"<p>judged at {as_of.isoformat()}.</p>"
        blocks = [self._site_data_block(row, as_of) for row in rows]
        body = f"""
<h1>Site data</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor is deemed to have examined any Site Data referred
to in the PCC, supplemented by any information available to the
Contractor (GCC 14.1), and the PCC lists the Site Data. Record each
item here with its explicitly chosen source (referred to in the PCC,
information available to the Contractor, or another source that must
be named), its title and the date it was received or made available,
then the examination when it happens, with its date and who examined
it; a PCC item not yet examined is named here because the Contractor
is deemed to have examined it.
Source: World Bank SPD Small Works GCC 14.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall be deemed to have examined any Site
Data referred to in the PCC, supplemented by any
information available to the Contractor.)</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/site-data'>
<label>As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>Show at date</button></form>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th>
<th>PCC-listed</th>
<th>Contractor available</th>
<th>Other</th><th>Examined</th>
<th>Awaiting examination</th>
<th>PCC unexamined</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["pcc_listed"]}</td>
<td class='num'>{totals["contractor_available"]}</td>
<td class='num'>{totals["other"]}</td>
<td class='num'>{totals["examined"]}</td>
<td class='num'>{totals["awaiting_examination"]}</td>
<td class='num'>{totals["pcc_unexamined"]}</td></tr></table></div>
{"".join(blocks) or "<p>no site data yet.</p>"}
<div class='card'><h2>New site data</h2>
<form method='post' action='/contracts/{contract_id}/site-data'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Source *</label>
<select name='source' required>
<option value=''>choose</option>
<option value='pcc_listed'>referred to in the PCC</option>
<option value='contractor_available'>available to the Contractor</option>
<option value='other'>other named source</option>
</select></div>
<div><label>Other source name</label><input name='source_name'></div>
<div><label>Title *</label><input name='title' required></div>
<div><label>Received *</label>
<input name='received_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record site data</button></form></div>"""
        return page("Site data", body)

    def _site_data_block(self, row: dict[str, Any], as_of: date | None) -> str:
        standing = site_data_standing(row, as_of)
        forms = []
        if row["examined_date"]:
            fact = f"Examined: {esc(row['examined_date'])} — {esc(row['examined_by'])}"
            forms.append(f"""
<form method='post' action='/site-data/{row["id"]}/withdraw-examination'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw examination</button></form>""")
        else:
            fact = "not examined yet"
            forms.append(f"""
<form method='post' action='/site-data/{row["id"]}/examine'>
<label>Examined *</label>
<input name='examined_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required>
<label>Examined by *</label>
<input name='examined_by' required>
<button class='secondary'>Record examination</button></form>""")
        forms.append(f"""
<form method='post' action='/site-data/{row["id"]}/correct'>
<div class='grid'>
<div><label>Title *</label><input name='title' value='{esc(row["title"])}' required></div>
<div><label>Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct title &amp; description</button></form>""")
        source_name = f" | {esc(row['source_name'])}" if row["source_name"] else ""
        return f"""
<div class='card'><h2>Site data {esc(row["reference"])}</h2>
<p>{esc(SOURCES[row["source"]])}{source_name} | {esc(row["title"])}<br>
Received: {esc(row["received_date"])} |
Status: <strong>{esc(row["status"])}</strong><br>
Description: {esc(row["description"])}<br>
{fact}<br>
Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("site-data", row, forms, "Cancel entry", "Restore entry")}"""

    def create_site_data(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_site_data(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/site-data")
        self.store.audit(contract_id, "site_data", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/site-data")

    def site_data_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_site_data(entry_id)
        if not row:
            return error_page(["site data entry not found"], status=404)
        try:
            if action == "examine":
                fields = {k: _first(form, k) for k in ("examined_date", "examined_by")}
                self.store.examine_site_data(entry_id, fields)
            elif action == "withdraw-examination":
                self.store.withdraw_site_data_examination(entry_id, _first(form, "reason"))
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("title", "description", "reason")}
                self.store.correct_site_data(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_site_data_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown site data action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/site-data")
        self.store.audit(row["contract_id"], f"site_data_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/site-data")
