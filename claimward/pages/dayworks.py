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
    "labour": "عمالة Labour",
    "plant": "معدات Plant",
    "material": "مواد Material",
    "": "من غير تصنيف مسجل — no category recorded",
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
                    standing = (
                        f"قابل للدفع، والتوقيع متأخر — payable, signed "
                        f"late by {late} day(s) against the two days of GCC 55.2"
                    )
                elif payable:
                    standing = "قابل للدفع — payable"
                else:
                    standing = f"مش قابل للدفع — {reason}"
                subtotals, subtotal, uplift, total = daywork_sheet_valuation(form)
                subtotal_rows = "".join(
                    f"<tr><td>{esc(_CATEGORY_LABELS.get(category, category))}</td>"
                    f"<td class='num'>{fmt(subtotals[category])}</td></tr>"
                    for category in (*DAYWORK_CATEGORIES, "")
                    if category in subtotals
                )
                if form.get("percentage") is None:
                    percentage_text = "مش مسجلة — no percentage recorded"
                else:
                    percentage_text = f"{esc(form['percentage'])}%"
                valuation_html = f"""
<table><tr><th>التصنيف Category</th><th>المجموع الفرعي Subtotal</th></tr>
{subtotal_rows}
<tr><td>المجموع قبل النسبة Subtotal</td>
<td class='num'>{fmt(subtotal)}</td></tr>
<tr><td>النسبة Percentage {percentage_text} — قيمة النسبة Uplift</td>
<td class='num'>{fmt(uplift)}</td></tr>
<tr><td><strong>إجمالي النموذج Sheet total</strong></td>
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
                    signature = f"موقّع Signed {esc(form['signed_date'])} بواسطة by {esc(form['signer'])}"
                    sign_form = f"""
<form method='post' action='/daywork-forms/{form["id"]}/unsign'>
<input name='reason' placeholder='سبب سحب التوقيع Reason' required>
<button class='secondary'>اسحب التوقيع بسبب — Withdraw signature</button></form>"""
                else:
                    signature = "لسه مش موقّع — not signed yet"
                    sign_form = f"""
<form method='post' action='/daywork-forms/{form["id"]}/sign'>
<input name='signed_date' placeholder='تاريخ التوقيع Signed date YYYY-MM-DD' required>
<input name='signer' placeholder='الموقّع Signer' required>
<button class='secondary'>سجل التوقيع — Record signature</button></form>"""
                action_name = "cancel" if form["status"] == "standing" else "restore"
                action_label = (
                    "الغِ النموذج بسبب — Cancel form"
                    if action_name == "cancel"
                    else "استرجع النموذج بسبب — Restore form"
                )
                form_blocks.append(f"""
<div class='card'><h3>نموذج Form {esc(form["reference"])}</h3>
<p>تاريخ الشغل Work date: {esc(form["work_date"])} |
المبلغ Amount: <span class='num'>{fmt(form["amount"])}</span>
{esc(form["currency"])} | {signature} |
الحالة Standing: <strong>{esc(standing)}</strong></p>
<table><tr><th>التصنيف Category</th><th>المورد Resource</th>
<th>الوحدة Unit</th><th>الكمية/الساعات Quantity/hours</th>
<th>الفئة Rate</th><th>القيمة Value</th></tr>
{lines_html}</table>
{valuation_html}
{sign_form}
<form method='post' action='/daywork-forms/{form["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(form["history"])}</small></p></div>""")
            action_name = "cancel" if instruction["status"] == "standing" else "restore"
            action_label = (
                "الغِ التعليمات بسبب — Cancel instruction"
                if action_name == "cancel"
                else "استرجع التعليمات بسبب — Restore instruction"
            )
            blocks.append(f"""
<div class='card'><h2>تعليمات Instruction {esc(instruction["reference"])}</h2>
<p>تاريخ التعليمات المكتوبة Written instruction date:
{esc(instruction["instruction_date"])} |
العملة Currency: {esc(instruction["currency"])} |
الحالة Status: <strong>{esc(instruction["status"])}</strong><br>
{esc(instruction["description"])}</p>
{"".join(form_blocks) or "<p>لسه مفيش نماذج — no forms yet.</p>"}
<div class='card'><h3>نموذج جديد — New form</h3>
<form method='post' action='/daywork-instructions/{instruction["id"]}/forms'>
<div class='grid'>
<div><label>مرجع النموذج Form reference *</label>
<input name='reference' required></div>
<div><label>تاريخ الشغل Work date *</label>
<input name='work_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>النسبة Percentage % * (من العقد؛ اكتب 0 لو مفيش نسبة —
from the contract; write 0 for no uplift)</label>
<input name='percentage' required></div>
</div>
<label>سطور الموارد Resource lines *
(سطر لكل مورد: category | resource | unit | quantity | rate —
التصنيف labour أو plant أو material، والكمية ساعات للعمالة والمعدات)</label>
<textarea name='lines' rows='4' required></textarea>
<button>سجل النموذج — Record form</button></form></div>
<form method='post' action='/daywork-instructions/{instruction["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(instruction["history"])}</small></p></div>""")
        body = f"""
<h1>اليوميات — Dayworks</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/dayworks.csv'>تصدير CSV — Export</a></p>
<p>فئات اليوميات بتتستخدم بس لما مدير المشروع يدي تعليمات مكتوبة
مقدمًا لشغل إضافي يتدفع بالطريقة دي (GCC 55.1). الشغل بيتسجل على
نماذج معتمدة، وكل نموذج بيتراجع ويتوقّع من مدير المشروع خلال
يومين من تنفيذ الشغل (GCC 55.2)، والدفع مشروط بنماذج موقّعة
(GCC 55.3). سجّل التعليمات ونماذجها وتوقيعها هنا؛ النموذج القابل
للدفع هو الواقف تحت تعليمات واقفة، شغله بعد التعليمات، وموقّع،
وغيره بيظهر بسبب عدم الدفع مسمّى. المصدر: World Bank SPD Small
Works GCC 55.1-55.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Dayworks only on prior written instruction; forms signed within
two days; payment subject to signed forms.)</p>
<div class='card'><h2>الإجماليات — Totals by currency</h2>
<table><tr><th>العملة Currency</th><th>قابل للدفع Payable</th>
<th>منه توقيع متأخر Of which signed late</th>
<th>مش قابل للدفع Not payable</th></tr>
{totals_html or "<tr><td colspan='4'>لسه مفيش نماذج — no forms yet.</td></tr>"}
</table></div>
{"".join(blocks) or "<p>لسه مفيش تعليمات يوميات — no daywork instructions yet.</p>"}
<div class='card'><h2>تعليمات جديدة — New instruction</h2>
<form method='post' action='/contracts/{contract_id}/dayworks'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>تاريخ التعليمات Instruction date *</label>
<input name='instruction_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>سجل التعليمات — Record instruction</button></form></div>"""
        return page("اليوميات", body)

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
