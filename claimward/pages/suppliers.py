"""Suppliers register page (SPD GCC 27.1-27.4)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_suppliers import ENTRY_FIELDS, KINDS, supplier_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page, withdraw_form

_RECORD_ACTIONS = {
    "require-remedy": ("require_supplier_remedy", ("remedy_required_date", "description")),
    "remedied": ("record_supplier_remedied", ("remedied_date", "description")),
    "substitute": (
        "record_supplier_substitution",
        ("substituted_date", "substitute_supplier", "description"),
    ),
    "correct": ("correct_supplier", ("supplier", "description", "reason")),
}

_WITHDRAW_ACTIONS = {
    "withdraw-remedy": "remedy",
    "withdraw-remedied": "remedied",
    "withdraw-substitution": "substitution",
}


class SuppliersMixin(PageHost):
    def suppliers_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(self.store, contract_id, query, "suppliers", parse=True)
        if error is not None:
            return error
        rows = self.store.list_suppliers(contract_id)
        totals = self.store.supplier_totals(contract_id, as_of.isoformat() if as_of else None)
        if as_of is None:
            as_of_note = (
                "<p>Choose an as_of date to judge how long open entries "
                "have been open; without one, dates are named with no "
                "day-count judgement.</p>"
            )
        else:
            as_of_note = f"<p>judged at {as_of.isoformat()}.</p>"
        blocks = [self._supplier_block(row, as_of) for row in rows]
        body = f"""
<h1>Suppliers</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The contractor takes steps requiring its suppliers (other
than Subcontractors) not to employ forced labor, including
trafficking in persons (GCC 27.1), or child labor (27.2),
and to adopt adequate procedures and mitigation measures for
serious safety issues concerning their personnel (27.3).
Natural resource materials are taken only from suppliers who
can demonstrate, through the required certifications and
verification, that obtaining them does not contribute to a
risk of significant conversion or degradation of natural or
critical habitats (27.4). If a case or issue is identified,
the contractor requires the supplier to remedy it; if the
supplier does not remedy it (or can no longer demonstrate
this for natural resource materials), the contractor
substitutes it within a reasonable period with a supplier
that can manage these risks or demonstrate this. Record each
case here with its explicitly chosen kind, the date it was
identified and its description, then the requirement on the
supplier to remedy it and the remedy itself, or the
substitution by a named substitute supplier, when they
happen; "reasonable period" has no number in the source, so
no number is guessed, and an open case is judged for how
long it has been open only at an as-of date you choose.
Source: World Bank SPD Small Works GCC 27.1–27.4
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/suppliers'>
<label>As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>Show at date</button></form>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Forced labor</th>
<th>Child labor</th><th>Serious safety</th>
<th>Natural resource</th>
<th>Remedy required</th><th>Remedied</th>
<th>Substituted</th><th>Open</th>
<th>Awaiting substitution</th>
<th>Awaiting remedy requirement</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["forced_labor"]}</td>
<td class='num'>{totals["child_labor"]}</td>
<td class='num'>{totals["serious_safety"]}</td>
<td class='num'>{totals["natural_resource"]}</td>
<td class='num'>{totals["remedy_required"]}</td>
<td class='num'>{totals["remedied"]}</td>
<td class='num'>{totals["substituted"]}</td>
<td class='num'>{totals["open"]}</td>
<td class='num'>{totals["awaiting_substitution"]}</td>
<td class='num'>{totals["awaiting_remedy_requirement"]}</td></tr></table></div>
{"".join(blocks) or "<p>no supplier cases yet.</p>"}
<div class='card'><h2>New supplier case</h2>
<form method='post' action='/contracts/{contract_id}/suppliers'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>
<option value='forced_labor'>forced labor (27.1)</option>
<option value='child_labor'>child labor (27.2)</option>
<option value='serious_safety'>serious safety (27.3)</option>
<option value='natural_resource'>natural resource (27.4)</option>
</select></div>
<div><label>Supplier *</label><input name='supplier' required></div>
<div><label>Identified *</label>
<input name='identified_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record supplier case</button></form></div>"""
        return page("Suppliers", body)

    def _supplier_block(self, row: dict[str, Any], as_of: date | None) -> str:
        standing = supplier_standing(row, as_of)
        facts = []
        forms = []
        if row["remedy_required_date"]:
            facts.append(f"Remedy required: {esc(row['remedy_required_date'])}")
            forms.append(self._withdraw_form(row, "withdraw-remedy", "Withdraw remedy requirement"))
        else:
            facts.append("remedy not yet required")
            forms.append(f"""
<form method='post' action='/suppliers/{row["id"]}/require-remedy'>
<label>Remedy required *</label>
<input name='remedy_required_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required>
<label>What was required *</label>
<textarea name='description' rows='2' required></textarea>
<button class='secondary'>Record remedy required</button></form>""")
        if row["remedied_date"]:
            facts.append(f"Remedied: {esc(row['remedied_date'])}")
            forms.append(self._withdraw_form(row, "withdraw-remedied", "Withdraw remedy"))
        else:
            forms.append(f"""
<form method='post' action='/suppliers/{row["id"]}/remedied'>
<label>Remedied *</label>
<input name='remedied_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required>
<label>Remedy description *</label>
<textarea name='description' rows='2' required></textarea>
<button class='secondary'>Record remedy</button></form>""")
        if row["substituted_date"]:
            facts.append(f"Substituted: {esc(row['substituted_date'])} by {esc(row['substitute_supplier'])}")
            forms.append(self._withdraw_form(row, "withdraw-substitution", "Withdraw substitution"))
        else:
            forms.append(f"""
<form method='post' action='/suppliers/{row["id"]}/substitute'>
<div class='grid'>
<div><label>Substituted *</label>
<input name='substituted_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Substitute supplier *</label>
<input name='substitute_supplier' required></div>
</div>
<label>Substitution description *</label>
<textarea name='description' rows='2' required></textarea>
<button class='secondary'>Record substitution</button></form>""")
        forms.append(f"""
<form method='post' action='/suppliers/{row["id"]}/correct'>
<div class='grid'>
<div><label>Supplier *</label><input name='supplier' value='{esc(row["supplier"])}' required></div>
<div><label>Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct supplier &amp; description</button></form>""")
        return f"""
<div class='card'><h2>Supplier case {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["kind"]])} | {esc(row["supplier"])}<br>
Identified: {esc(row["identified_date"])} |
Status: <strong>{esc(row["status"])}</strong><br>
Description: {esc(row["description"])}<br>
{"<br>".join(facts)}<br>
Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("suppliers", row, forms, "Cancel entry", "Restore entry")}"""

    @staticmethod
    def _withdraw_form(row: dict[str, Any], action: str, label: str) -> str:
        return withdraw_form("suppliers", row, action, label)

    def create_supplier(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_supplier(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/suppliers")
        self.store.audit(contract_id, "supplier", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/suppliers")

    def supplier_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_supplier(entry_id)
        if not row:
            return error_page(["supplier entry not found"], status=404)
        try:
            if action in _RECORD_ACTIONS:
                method, keys = _RECORD_ACTIONS[action]
                fields = {k: _first(form, k) for k in keys}
                getattr(self.store, method)(entry_id, fields)
            elif action in _WITHDRAW_ACTIONS:
                self.store.withdraw_supplier_fact(entry_id, _WITHDRAW_ACTIONS[action], _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_supplier_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown supplier action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/suppliers")
        self.store.audit(row["contract_id"], f"supplier_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/suppliers")
