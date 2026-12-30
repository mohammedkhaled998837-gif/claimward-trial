"""Other contractors & site sharing register page (SPD GCC 8.1-8.2)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_other_contractors import KINDS, SOURCES, other_contractor_standing, overlap_days
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page, withdraw_form

_RECORD_ACTIONS = {
    "start": ("record_other_contractor_start", ("started_date",)),
    "finish": ("record_other_contractor_finish", ("finished_date",)),
    "modify": (
        "record_other_contractor_modification",
        ("notified_date", "new_start", "new_end", "description"),
    ),
    "correct": ("correct_other_contractor", ("party", "facilities", "reason")),
}

_WITHDRAW_ACTIONS = {
    "withdraw-start": "start",
    "withdraw-finish": "finish",
    "withdraw-modification": "modification",
}


class OtherContractorsMixin(PageHost):
    def other_contractors_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "other-contractors", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_other_contractors(contract_id)
        totals = self.store.other_contractor_totals(contract_id, as_of.isoformat() if as_of else None)
        if as_of is None:
            as_of_note = (
                "<p>Choose an as_of date to judge awaiting start and "
                "upcoming; without one, schedule dates are named with "
                "no day-count judgement.</p>"
            )
        else:
            as_of_note = f"<p>judged at {as_of.isoformat()}.</p>"
        blocks = [self._other_contractor_block(row, rows, as_of) for row in rows]
        body = f"""
<h1>Other contractors &amp; site sharing</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor shall cooperate and share the Site with
other contractors, public authorities, utilities and the
Employer between the dates in the Schedule of Other
Contractors referred to in the PCC, and shall provide them
with the facilities and services described in the Schedule;
the Employer may modify the Schedule and shall notify the
Contractor of the modification (GCC 8.1). Also, as specified
in the Specification or instructed by the Project Manager,
the Contractor shall cooperate and give appropriate
opportunities to the Employer's personnel or others who have
been notified to carry out any environmental and social
assessment (GCC 8.2). Record each sharing here with its
explicitly chosen kind and source, its schedule dates and
the facilities owed as written, and then the sharing start
and finish and schedule modifications, with their
notification dates, when they happen; a late start and a
finish after the end of the schedule are recorded facts,
named with their days and not rejected, and overlap between
standing schedules is counted in inclusive days.
Source: World Bank SPD Small Works GCC 8.1–8.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/other-contractors'>
<label>As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>Show at date</button></form>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Started</th>
<th>Finished</th><th>Late start</th>
<th>Overrun</th><th>Modifications</th>
<th>Awaiting start</th><th>Upcoming</th>
<th>Overlapping pairs</th>
<th>Overlap days</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["started"]}</td>
<td class='num'>{totals["finished"]}</td>
<td class='num'>{totals["late_start"]}</td>
<td class='num'>{totals["overrun"]}</td>
<td class='num'>{totals["modifications"]}</td>
<td class='num'>{totals["awaiting_start"]}</td>
<td class='num'>{totals["upcoming"]}</td>
<td class='num'>{totals["overlapping_pairs"]}</td>
<td class='num'>{totals["overlap_days"]}</td></tr></table></div>
{"".join(blocks) or "<p>no site sharing yet.</p>"}
<div class='card'><h2>New site sharing</h2>
<form method='post' action='/contracts/{contract_id}/other-contractors'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>
<option value='other_contractor'>other contractor</option>
<option value='public_authority'>public authority</option>
<option value='utility'>utility</option>
<option value='employer'>Employer</option>
<option value='es_assessment'>ES assessment</option>
</select></div>
<div><label>Party *</label><input name='party' required></div>
<div><label>Source *</label>
<select name='source' required>
<option value=''>choose</option>
<option value='schedule'>Schedule (PCC)</option>
<option value='specification'>Specification</option>
<option value='pm_instruction'>PM instruction</option>
</select></div>
<div><label>Schedule start *</label>
<input name='schedule_start' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Schedule end *</label>
<input name='schedule_end' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
</div>
<label>Facilities &amp; services owed *</label>
<textarea name='facilities' rows='3' required></textarea>
<button>Record site sharing</button></form></div>"""
        return page("Other contractors & site sharing", body)

    def _other_contractor_block(self, row: dict[str, Any], rows: list[dict[str, Any]], as_of: date | None) -> str:
        standing = other_contractor_standing(row, as_of)
        facts = []
        forms = []
        overlaps = [
            f"{esc(other['reference'])}: {overlap_days(row, other)} days"
            for other in rows
            if other["id"] != row["id"]
            and other["status"] == "standing"
            and row["status"] == "standing"
            and overlap_days(row, other)
        ]
        if overlaps:
            facts.append("Schedule overlap with " + ", ".join(overlaps))
        if row["started_date"]:
            facts.append(f"Sharing started: {esc(row['started_date'])}")
            forms.append(self._withdraw_form(row, "withdraw-start", "Withdraw start"))
        else:
            facts.append("sharing not started yet")
            forms.append(f"""
<form method='post' action='/other-contractors/{row["id"]}/start'>
<label>Sharing started *</label>
<input name='started_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required>
<button class='secondary'>Record start</button></form>""")
        if row["finished_date"]:
            facts.append(f"Sharing finished: {esc(row['finished_date'])}")
            forms.append(self._withdraw_form(row, "withdraw-finish", "Withdraw finish"))
        else:
            facts.append("sharing not finished yet")
            forms.append(f"""
<form method='post' action='/other-contractors/{row["id"]}/finish'>
<label>Sharing finished *</label>
<input name='finished_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required>
<button class='secondary'>Record finish</button></form>""")
        if row["prev_start"]:
            facts.append(f"Last schedule modification notified: {esc(row['modification_notified'])}")
            forms.append(self._withdraw_form(row, "withdraw-modification", "Withdraw modification"))
        forms.append(f"""
<form method='post' action='/other-contractors/{row["id"]}/modify'>
<div class='grid'>
<div><label>Modification notified *</label>
<input name='notified_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>New start *</label>
<input name='new_start' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>New end *</label>
<input name='new_end' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
</div>
<label>Modification description *</label>
<textarea name='description' rows='2' required></textarea>
<button class='secondary'>Record schedule modification</button></form>
<form method='post' action='/other-contractors/{row["id"]}/correct'>
<div class='grid'>
<div><label>Party *</label><input name='party' value='{esc(row["party"])}' required></div>
<div><label>Facilities *</label>
<input name='facilities' value='{esc(row["facilities"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct party &amp; facilities</button></form>""")
        return f"""
<div class='card'><h2>Site sharing {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["kind"]])} | {esc(row["party"])} |
{esc(SOURCES[row["source"]])}<br>
Schedule: {esc(row["schedule_start"])} to {esc(row["schedule_end"])}
(original: {esc(row["original_start"])} to {esc(row["original_end"])}) |
Status: <strong>{esc(row["status"])}</strong><br>
Facilities: {esc(row["facilities"])}<br>
{"<br>".join(facts)}<br>
Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("other-contractors", row, forms, "Cancel entry", "Restore entry")}"""

    @staticmethod
    def _withdraw_form(row: dict[str, Any], action: str, label: str) -> str:
        return withdraw_form("other-contractors", row, action, label)

    def create_other_contractor(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {
            k: _first(form, k)
            for k in (
                "reference",
                "kind",
                "party",
                "source",
                "schedule_start",
                "schedule_end",
                "facilities",
            )
        }
        try:
            self.store.create_other_contractor(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/other-contractors")
        self.store.audit(contract_id, "other_contractor", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/other-contractors")

    def other_contractor_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_other_contractor(entry_id)
        if not row:
            return error_page(["other-contractor entry not found"], status=404)
        try:
            if action in _RECORD_ACTIONS:
                method, keys = _RECORD_ACTIONS[action]
                fields = {k: _first(form, k) for k in keys}
                getattr(self.store, method)(entry_id, fields)
            elif action in _WITHDRAW_ACTIONS:
                self.store.withdraw_other_contractor_fact(entry_id, _WITHDRAW_ACTIONS[action], _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_other_contractor_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown other-contractor action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/other-contractors")
        self.store.audit(row["contract_id"], f"other_contractor_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/other-contractors")
