"""Dayworks register page (SPD GCC 55.1-55.3)."""

from __future__ import annotations

import csv
import io
from datetime import date
from decimal import Decimal

from ..money import fmt
from ..store_dayworks import DAYWORK_CATEGORIES, daywork_form_standing, daywork_sheet_valuation
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_CATEGORY_LABELS = {
    "labour": "Labour",
    "plant": "Plant",
    "material": "Material",
    "": "no category recorded",
}


class DayworksMixin(PageHost):
    def dayworks_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        instructions = self.store.list_daywork_instructions(contract_id)
        forms = self.store.list_daywork_forms(contract_id)
        totals = self.store.daywork_totals(contract_id)
        totals_html = "".join(
            f"<tr><td>{esc(currency)}</td>"
            f"<td class='num'>{fmt(bucket['payable'])}</td>"
            f"<td class='num'>{fmt(bucket['signed_late'])}</td>"
            f"<td class='num'>{fmt(bucket['not_payable'])}</td></tr>"
            for currency, bucket in sorted(totals.items())
        )
        blocks = []
        for instruction in instructions:
            own = [f for f in forms if f["instruction_id"] == instruction["id"]]
            form_blocks = []
            for form in own:
                payable, signed_late, reason = daywork_form_standing(form)
                if payable and signed_late:
                    late = (date.fromisoformat(form["signed_date"]) - date.fromisoformat(form["work_date"])).days - 2
                    standing = f"payable, signed late by {late} day(s) against the two days of GCC 55.2"
                elif payable:
                    standing = "payable"
                else:
                    standing = f"not payable — {reason}"
                subtotals, subtotal, uplift, total = daywork_sheet_valuation(form)
                subtotal_rows = "".join(
                    f"<tr><td>{esc(_CATEGORY_LABELS.get(category, category))}</td>"
                    f"<td class='num'>{fmt(subtotals[category])}</td></tr>"
                    for category in (*DAYWORK_CATEGORIES, "")
                    if category in subtotals
                )
                if form.get("percentage") is None:
                    percentage_text = "no percentage recorded"
                else:
                    percentage_text = f"{esc(form['percentage'])}%"
                valuation_html = f"""
<table><tr><th>Category</th><th>Subtotal</th></tr>
{subtotal_rows}
<tr><td>Subtotal</td>
<td class='num'>{fmt(subtotal)}</td></tr>
<tr><td>Percentage {percentage_text} — Uplift</td>
<td class='num'>{fmt(uplift)}</td></tr>
<tr><td><strong>Sheet total</strong></td>
<td class='num'><strong>{fmt(total)}</strong></td></tr></table>"""
                lines_html = "".join(
                    f"<tr><td>{esc(_CATEGORY_LABELS.get(line.get('category') or '', line.get('category')))}</td>"
                    f"<td>{esc(line['resource'])}</td><td>{esc(line['unit'])}</td>"
                    f"<td class='num'>{fmt(line['quantity'])}</td>"
                    f"<td class='num'>{fmt(line['rate'])}</td>"
                    f"<td class='num'>{fmt(Decimal(line['quantity']) * Decimal(line['rate']))}</td></tr>"
                    for line in form["lines"]
                )
                if form["signed_date"]:
                    signature = f"Signed {esc(form['signed_date'])} by {esc(form['signer'])}"
                    sign_form = f"""
<form method='post' action='/daywork-forms/{form["id"]}/unsign'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw signature</button></form>"""
                else:
                    signature = "not signed yet"
                    sign_form = f"""
<form method='post' action='/daywork-forms/{form["id"]}/sign'>
<input name='signed_date' placeholder='Signed date YYYY-MM-DD' required>
<input name='signer' placeholder='Signer' required>
<button class='secondary'>Record signature</button></form>"""
                action_name = "cancel" if form["status"] == "standing" else "restore"
                action_label = "Cancel form" if action_name == "cancel" else "Restore form"
                form_blocks.append(f"""
<div class='card'><h3>Form {esc(form["reference"])}</h3>
<p>Work date: {esc(form["work_date"])} |
Amount: <span class='num'>{fmt(form["amount"])}</span>
{esc(form["currency"])} | {signature} |
Standing: <strong>{esc(standing)}</strong></p>
<table><tr><th>Category</th><th>Resource</th>
<th>Unit</th><th>Quantity/hours</th>
<th>Rate</th><th>Value</th></tr>
{lines_html}</table>
{valuation_html}
{sign_form}
<form method='post' action='/daywork-forms/{form["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(form["history"])}</small></p></div>""")
            action_name = "cancel" if instruction["status"] == "standing" else "restore"
            action_label = "Cancel instruction" if action_name == "cancel" else "Restore instruction"
            blocks.append(f"""
<div class='card'><h2>Instruction {esc(instruction["reference"])}</h2>
<p>Written instruction date:
{esc(instruction["instruction_date"])} |
Currency: {esc(instruction["currency"])} |
Status: <strong>{esc(instruction["status"])}</strong><br>
{esc(instruction["description"])}</p>
{"".join(form_blocks) or "<p>no forms yet.</p>"}
<div class='card'><h3>New form</h3>
<form method='post' action='/daywork-instructions/{instruction["id"]}/forms'>
<div class='grid'>
<div><label>Form reference *</label>
<input name='reference' required></div>
<div><label>Work date *</label>
<input name='work_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Percentage % * (from the contract; write 0 for no uplift)</label>
<input name='percentage' required></div>
</div>
<label>Resource lines *
(one line per resource: category | resource | unit | quantity | rate —
the category is labour or plant or material, and the quantity is
hours for labour and plant)</label>
<textarea name='lines' rows='4' required></textarea>
<button>Record form</button></form></div>
<form method='post' action='/daywork-instructions/{instruction["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(instruction["history"])}</small></p></div>""")
        body = f"""
<h1>Dayworks</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a> |
<a href='/contracts/{contract_id}/dayworks.csv'>Export CSV</a></p>
<p>Daywork rates are used only when the Project Manager gives prior
written instructions for additional work to be paid for in this way
(GCC 55.1). The work is recorded on approved forms, and each form
is checked and signed by the Project Manager within two days of
the work being done (GCC 55.2), and payment is subject to signed
forms (GCC 55.3). Record the instructions, their forms and their
signatures here; a payable form is a standing form under a
standing instruction, with its work after the instruction, and
signed, and any other form is shown with its reason for not being
payable named. Source: World Bank SPD Small Works GCC 55.1-55.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Dayworks only on prior written instruction; forms signed within
two days; payment subject to signed forms.)</p>
<div class='card'><h2>Totals by currency</h2>
<table><tr><th>Currency</th><th>Payable</th>
<th>Of which signed late</th>
<th>Not payable</th></tr>
{totals_html or "<tr><td colspan='4'>no forms yet.</td></tr>"}
</table></div>
{"".join(blocks) or "<p>no daywork instructions yet.</p>"}
<div class='card'><h2>New instruction</h2>
<form method='post' action='/contracts/{contract_id}/dayworks'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Instruction date *</label>
<input name='instruction_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Currency *</label><input name='currency' required></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record instruction</button></form></div>"""
        return page("Dayworks", body)

    def create_daywork_instruction(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ("reference", "instruction_date", "description", "currency")}
        try:
            self.store.create_daywork_instruction(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/dayworks")
        self.store.audit(contract_id, "daywork_instruction", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/dayworks")

    def daywork_instruction_action(self, instruction_id: int, form: Form, action: str) -> Response:
        row = self.store.get_daywork_instruction(instruction_id)
        if not row:
            return error_page(["daywork instruction not found"], status=404)
        status = {"cancel": "cancelled", "restore": "standing"}.get(action)
        if status is None:  # pragma: no cover - routes only pass known actions
            return error_page([f"unknown daywork instruction action {action}"], status=404)
        try:
            self.store.set_daywork_instruction_status(instruction_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/dayworks")
        self.store.audit(row["contract_id"], f"daywork_instruction_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/dayworks")

    def create_daywork_form(self, instruction_id: int, form: Form) -> Response:
        instruction = self.store.get_daywork_instruction(instruction_id)
        if not instruction:
            return error_page(["daywork instruction not found"], status=404)
        fields = {k: _first(form, k) for k in ("reference", "work_date", "lines", "percentage")}
        try:
            self.store.create_daywork_form(instruction_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{instruction['contract_id']}/dayworks")
        self.store.audit(instruction["contract_id"], "daywork_form", str(fields["reference"]))
        return redirect(f"/contracts/{instruction['contract_id']}/dayworks")

    def daywork_form_action(self, form_id: int, form: Form, action: str) -> Response:
        row = self.store.get_daywork_form(form_id)
        if not row:
            return error_page(["daywork form not found"], status=404)
        try:
            if action == "sign":
                self.store.sign_daywork_form(form_id, _first(form, "signed_date"), _first(form, "signer"))
            elif action == "unsign":
                self.store.unsign_daywork_form(form_id, _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_daywork_form_status(form_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown daywork form action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/dayworks")
        self.store.audit(row["contract_id"], f"daywork_form_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/dayworks")

    def dayworks_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "instruction",
                "form",
                "work_date",
                "currency",
                "category",
                "resource",
                "unit",
                "quantity",
                "rate",
                "value",
                "subtotal",
                "percentage",
                "uplift",
                "sheet_total",
                "signed_date",
                "signer",
                "standing",
            ]
        )
        for form in self.store.list_daywork_forms(contract_id):
            _subtotals, subtotal, uplift, total = daywork_sheet_valuation(form)
            payable, _late, reason = daywork_form_standing(form)
            standing = "payable" if payable else reason
            for line in form["lines"]:
                value = Decimal(line["quantity"]) * Decimal(line["rate"])
                writer.writerow(
                    [
                        _safe_csv_cell(form["instruction_reference"]),
                        _safe_csv_cell(form["reference"]),
                        form["work_date"],
                        _safe_csv_cell(form["currency"]),
                        _safe_csv_cell(line.get("category") or ""),
                        _safe_csv_cell(line["resource"]),
                        _safe_csv_cell(line["unit"]),
                        line["quantity"],
                        line["rate"],
                        str(value),
                        str(subtotal),
                        form.get("percentage") or "",
                        str(uplift),
                        str(total),
                        form["signed_date"] or "",
                        _safe_csv_cell(form["signer"]),
                        _safe_csv_cell(standing),
                    ]
                )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode(),
            {"Content-Disposition": "attachment; filename=dayworks.csv"},
        )
