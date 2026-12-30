"""Key personnel and equipment register page (SPD GCC 9.1-9.2)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_key_personnel import ENTRY_FIELDS, GROUNDS, KINDS, SOURCES, key_personnel_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page, withdraw_form

_RECORD_ACTIONS = {
    "decision": ("record_key_personnel_decision", ("decision", "decision_date", "qualifications")),
    "removal": (
        "record_key_personnel_removal",
        ("ground", "removal_date", "replacement_appropriate", "replacement", "description"),
    ),
    "correct": ("correct_key_personnel", ("name", "role", "reason")),
}

_WITHDRAW_ACTIONS = {
    "withdraw-decision": "decision",
    "withdraw-removal": "removal",
}


class KeyPersonnelMixin(PageHost):
    def key_personnel_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "key-personnel", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_key_personnel(contract_id)
        totals = self.store.key_personnel_totals(contract_id, as_of.isoformat() if as_of else None)
        if as_of is None:
            as_of_note = (
                "<p>Choose an as_of date to judge how long proposals "
                "have awaited the Project Manager's decision; without "
                "one, dates are named with no day-count judgement.</p>"
            )
        else:
            as_of_note = f"<p>judged at {as_of.isoformat()}.</p>"
        blocks = [self._key_personnel_block(row, as_of) for row in rows]
        body = f"""
<h1>Key personnel &amp; equipment</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor employs the Key Personnel and uses the Equipment
identified in its Bid to execute the Works, or other personnel and
equipment approved by the Project Manager. The Project Manager does
not approve a proposed replacement for Key Personnel or Equipment
unless its relevant qualifications or characteristics are
substantially equal to or better than those proposed in the Bid
(GCC 9.1). The Project Manager may require the removal of any
person employed on the Site or the Works, including Key Personnel,
on the GCC 9.2 (a)–(g) grounds; the Contractor then promptly
appoints a suitable replacement with equivalent skills and
experience, if that is appropriate. Record each Key Person, item of
Equipment and other person here with their kind and source chosen
explicitly, the Project Manager's decision when it happens, and any
removal with its ground and the named replacement or the statement
that a replacement is not appropriate. Approval of a replacement
whose recorded qualifications are below the Bid is refused by name.
Source: World Bank SPD Small Works GCC 9.1–9.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/key-personnel'>
<label>As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>Show at date</button></form>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Key Personnel</th>
<th>Equipment</th><th>Other personnel</th>
<th>Approved</th><th>Rejected</th>
<th>Awaiting decision</th><th>Removed</th>
<th>Replacements</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["key_personnel"]}</td>
<td class='num'>{totals["equipment"]}</td>
<td class='num'>{totals["other_personnel"]}</td>
<td class='num'>{totals["approved"]}</td>
<td class='num'>{totals["rejected"]}</td>
<td class='num'>{totals["awaiting_decision"]}</td>
<td class='num'>{totals["removed"]}</td>
<td class='num'>{totals["replacements"]}</td></tr></table></div>
{"".join(blocks) or "<p>no key personnel or equipment yet.</p>"}
<div class='card'><h2>New entry</h2>
<form method='post' action='/contracts/{contract_id}/key-personnel'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>
<option value='key_personnel'>Key Personnel (9.1)</option>
<option value='equipment'>Equipment (9.1)</option>
<option value='other_personnel'>other personnel (9.1)</option>
</select></div>
<div><label>Name / equipment *</label><input name='name' required></div>
<div><label>Role / use *</label><input name='role' required></div>
<div><label>Source *</label>
<select name='source' required>
<option value=''>choose</option>
<option value='bid'>identified in the Bid</option>
<option value='pm_approved_other'>other, for PM approval</option>
<option value='replacement'>proposed replacement</option>
</select></div>
<div><label>Replaces (replacement only)</label><input name='replaces'></div>
<div><label>Proposed *</label>
<input name='proposed_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
</div>
<button>Record entry</button></form></div>"""
        return page("Key personnel & equipment", body)

    def _key_personnel_block(self, row: dict[str, Any], as_of: date | None) -> str:
        standing = key_personnel_standing(row, as_of)
        facts = []
        forms = []
        if row["decision"]:
            facts.append(f"PM decision: {esc(row['decision'])} {esc(row['decision_date'])}")
            forms.append(self._withdraw_form(row, "withdraw-decision", "Withdraw decision"))
        else:
            facts.append("awaiting PM decision")
            forms.append(f"""
<form method='post' action='/key-personnel/{row["id"]}/decision'>
<div class='grid'>
<div><label>Decision *</label>
<select name='decision' required>
<option value=''>choose</option>
<option value='approved'>approved</option>
<option value='rejected'>rejected</option>
</select></div>
<div><label>Decision date *</label>
<input name='decision_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Qualifications *</label>
<select name='qualifications' required>
<option value=''>choose</option>
<option value='equal_or_better'>substantially equal or better</option>
<option value='below'>below the Bid</option>
<option value='not_applicable'>not a replacement</option>
</select></div>
</div>
<button class='secondary'>Record decision</button></form>""")
        if row["removal_date"]:
            facts.append(
                f"Removed: {esc(row['removal_date'])} — {esc(GROUNDS[row['removal_ground']])}"
                + (f"; replacement {esc(row['replacement'])}" if row["replacement"] else "; no suitable replacement")
            )
            forms.append(self._withdraw_form(row, "withdraw-removal", "Withdraw removal"))
        elif row["kind"] != "equipment":
            ground_options = "".join(f"<option value='{key}'>{esc(label)}</option>" for key, label in GROUNDS.items())
            forms.append(f"""
<form method='post' action='/key-personnel/{row["id"]}/removal'>
<div class='grid'>
<div><label>Ground (GCC 9.2) *</label>
<select name='ground' required>
<option value=''>choose</option>{ground_options}
</select></div>
<div><label>Removal date *</label>
<input name='removal_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Replacement appropriate? *</label>
<select name='replacement_appropriate' required>
<option value=''>choose</option>
<option value='yes'>yes, named below</option>
<option value='no'>not appropriate</option>
</select></div>
<div><label>Replacement</label><input name='replacement'></div>
</div>
<label>Description *</label>
<textarea name='description' rows='2' required></textarea>
<button class='secondary'>Record removal</button></form>""")
        forms.append(f"""
<form method='post' action='/key-personnel/{row["id"]}/correct'>
<div class='grid'>
<div><label>Name *</label><input name='name' value='{esc(row["name"])}' required></div>
<div><label>Role *</label><input name='role' value='{esc(row["role"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct name &amp; role</button></form>""")
        replaces = f" | replaces {esc(row['replaces'])}" if row["replaces"] else ""
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["name"])}</h2>
<p>{esc(KINDS[row["kind"]])} | {esc(row["role"])}<br>
Source: {esc(SOURCES[row["source"]])}{replaces}<br>
Proposed: {esc(row["proposed_date"])} |
Status: <strong>{esc(row["status"])}</strong><br>
{"<br>".join(facts)}<br>
Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("key-personnel", row, forms, "Cancel entry", "Restore entry")}"""

    @staticmethod
    def _withdraw_form(row: dict[str, Any], action: str, label: str) -> str:
        return withdraw_form("key-personnel", row, action, label)

    def create_key_personnel(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_key_personnel(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/key-personnel")
        self.store.audit(contract_id, "key_personnel", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/key-personnel")

    def key_personnel_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_key_personnel(entry_id)
        if not row:
            return error_page(["key personnel entry not found"], status=404)
        try:
            if action in _RECORD_ACTIONS:
                method, keys = _RECORD_ACTIONS[action]
                fields = {k: _first(form, k) for k in keys}
                getattr(self.store, method)(entry_id, fields)
            elif action in _WITHDRAW_ACTIONS:
                self.store.withdraw_key_personnel_fact(entry_id, _WITHDRAW_ACTIONS[action], _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_key_personnel_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown key personnel action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/key-personnel")
        self.store.audit(row["contract_id"], f"key_personnel_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/key-personnel")
