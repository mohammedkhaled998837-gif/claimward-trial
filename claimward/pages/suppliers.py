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
                "<p>اختار تاريخ عرض as_of عشان المفتوح يتحكم عليه بقاله "
                "قد إيه؛ من غيره التواريخ بتظهر بس من غير حكم بالأيام. "
                "(Choose an as_of date to judge how long open entries "
                "have been open; without one, dates are named with no "
                "day-count judgement.)</p>"
            )
        else:
            as_of_note = f"<p>الحكم عند {as_of.isoformat()} — judged at {as_of.isoformat()}.</p>"
        blocks = [self._supplier_block(row, as_of) for row in rows]
        body = f"""
<h1>الموردون — Suppliers</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول بياخد إجراءات يلزم بيها مورديه (غير المقاولين من
الباطن) ما يشغّلوش عمالة قسرية بما فيها الاتجار بالبشر
(GCC 27.1) ولا عمالة أطفال (27.2)، ويتبنّوا إجراءات وتدابير
تخفيف كافية لمشاكل السلامة الخطيرة اللي تخص أفرادهم (27.3).
والخامات الطبيعية بتتاخد بس من موردين يقدروا يثبتوا
بالشهادات والتحقق المطلوب إن الحصول عليها مش بيساهم في خطر
تحويل أو تدهور كبير للموائل الطبيعية أو الحرجة (27.4). لو
حالة أو مشكلة اتعرفت، المقاول يلزم المورد يصلّحها؛ ولو
المورد ما صلّحش (أو ما قدرش يكمل يثبت في الخامات الطبيعية)
المقاول يستبدله في فترة معقولة بمورد يقدر يدير المخاطر دي
أو يثبت. سجّل كل حالة هنا بنوعها المختار صراحة وتاريخ
معرفتها ووصفها، وبعدين إلزام المورد بالإصلاح والإصلاح نفسه
أو الاستبدال بمورد بديل مسمّى لما يحصلوا؛ «فترة معقولة»
مالهاش رقم في المصدر فمفيش رقم متخمّن، والمفتوح بيتحكم
عليه بقاله قد إيه عند تاريخ عرض تختاره بس.
المصدر: World Bank SPD Small Works GCC 27.1–27.4
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Require suppliers other than Subcontractors not to employ
forced or child labor and to address serious safety issues;
natural resource materials only from suppliers that can
demonstrate no significant habitat conversion/degradation;
identified cases are remedied by the supplier or the
supplier is substituted within a reasonable period.)</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/suppliers'>
<label>تاريخ العرض As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>اعرض عند التاريخ — Show at date</button></form>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>عمالة قسرية Forced labor</th>
<th>عمالة أطفال Child labor</th><th>سلامة خطيرة Serious safety</th>
<th>خامات طبيعية Natural resource</th>
<th>اتطلب إصلاحها Remedy required</th><th>اتصلّحت Remedied</th>
<th>اتستبدل موردها Substituted</th><th>مفتوحة Open</th>
<th>مستنية استبدال/إصلاح Awaiting substitution</th>
<th>مستنية طلب الإصلاح Awaiting remedy requirement</th></tr>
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
{"".join(blocks) or "<p>لسه مفيش حالات موردين — no supplier cases yet.</p>"}
<div class='card'><h2>حالة مورد جديدة — New supplier case</h2>
<form method='post' action='/contracts/{contract_id}/suppliers'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>
<option value='forced_labor'>عمالة قسرية — forced labor (27.1)</option>
<option value='child_labor'>عمالة أطفال — child labor (27.2)</option>
<option value='serious_safety'>مشكلة سلامة خطيرة — serious safety (27.3)</option>
<option value='natural_resource'>خامات طبيعية — natural resource (27.4)</option>
</select></div>
<div><label>المورد Supplier *</label><input name='supplier' required></div>
<div><label>تاريخ المعرفة Identified *</label>
<input name='identified_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>سجل الحالة — Record supplier case</button></form></div>"""
        return page("الموردون", body)

    def _supplier_block(self, row: dict[str, Any], as_of: date | None) -> str:
        standing = supplier_standing(row, as_of)
        facts = []
        forms = []
        if row["remedy_required_date"]:
            facts.append(f"اتطلب الإصلاح Remedy required: {esc(row['remedy_required_date'])}")
            forms.append(
                self._withdraw_form(row, "withdraw-remedy", "اسحب طلب الإصلاح بسبب — Withdraw remedy requirement")
            )
        else:
            facts.append("لسه ما اتطلبش الإصلاح من المورد — remedy not yet required")
            forms.append(f"""
<form method='post' action='/suppliers/{row["id"]}/require-remedy'>
<label>تاريخ طلب الإصلاح Remedy required *</label>
<input name='remedy_required_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required>
<label>وصف المطلوب What was required *</label>
<textarea name='description' rows='2' required></textarea>
<button class='secondary'>سجل طلب الإصلاح — Record remedy required</button></form>""")
        if row["remedied_date"]:
            facts.append(f"اتصلّحت Remedied: {esc(row['remedied_date'])}")
            forms.append(self._withdraw_form(row, "withdraw-remedied", "اسحب الإصلاح بسبب — Withdraw remedy"))
        else:
            forms.append(f"""
<form method='post' action='/suppliers/{row["id"]}/remedied'>
<label>تاريخ الإصلاح Remedied *</label>
<input name='remedied_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required>
<label>وصف الإصلاح Remedy description *</label>
<textarea name='description' rows='2' required></textarea>
<button class='secondary'>سجل الإصلاح — Record remedy</button></form>""")
        if row["substituted_date"]:
            facts.append(
                f"اتستبدل المورد Substituted: {esc(row['substituted_date'])} بـ by {esc(row['substitute_supplier'])}"
            )
            forms.append(
                self._withdraw_form(row, "withdraw-substitution", "اسحب الاستبدال بسبب — Withdraw substitution")
            )
        else:
            forms.append(f"""
<form method='post' action='/suppliers/{row["id"]}/substitute'>
<div class='grid'>
<div><label>تاريخ الاستبدال Substituted *</label>
<input name='substituted_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>المورد البديل Substitute supplier *</label>
<input name='substitute_supplier' required></div>
</div>
<label>وصف الاستبدال Substitution description *</label>
<textarea name='description' rows='2' required></textarea>
<button class='secondary'>سجل الاستبدال — Record substitution</button></form>""")
        forms.append(f"""
<form method='post' action='/suppliers/{row["id"]}/correct'>
<div class='grid'>
<div><label>المورد Supplier *</label><input name='supplier' value='{esc(row["supplier"])}' required></div>
<div><label>الوصف Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المورد والوصف — Correct supplier &amp; description</button></form>""")
        return f"""
<div class='card'><h2>حالة مورد Supplier case {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["kind"]])} | {esc(row["supplier"])}<br>
اتعرفت Identified: {esc(row["identified_date"])} |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوصف Description: {esc(row["description"])}<br>
{"<br>".join(facts)}<br>
الوضع Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("suppliers", row, forms, "الغِ الحالة بسبب — Cancel entry", "استرجع الحالة بسبب — Restore entry")}"""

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
