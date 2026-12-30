"""Local labor allocation page (SPD GCC 9.4.1)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..store_local_labor import ENTRY_FIELDS, local_labor_standing, local_share, local_shortfall
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = (
    "total_labor_cost",
    "local_labor_cost",
    "pcc_percent",
    "skilled",
    "semi_skilled",
    "unskilled",
    "reason",
)


def _fmt(value: Decimal) -> str:
    return format(value.normalize(), "f")


def _figure_inputs() -> str:
    return """
<div><label>تكلفة العمالة الكلية Total labor cost *</label>
<input name='total_labor_cost' required></div>
<div><label>تكلفة العمالة المحلية Local labor cost *</label>
<input name='local_labor_cost' required></div>
<div><label>نسبة PCC المطلوبة PCC required percent *</label>
<input name='pcc_percent' required></div>
<div><label>محليين مهرة Local skilled *</label>
<input name='skilled' required></div>
<div><label>محليين نصف مهرة Local semi-skilled *</label>
<input name='semi_skilled' required></div>
<div><label>محليين غير مهرة Local unskilled *</label>
<input name='unskilled' required></div>"""


class LocalLaborMixin(PageHost):
    def local_labor_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_local_labor(contract_id)
        totals = self.store.local_labor_totals(contract_id)
        blocks = [self._local_labor_block(row) for row in rows]
        currency_rows = "".join(
            f"<tr><td>{esc(currency)}</td>"
            f"<td class='num'>{_fmt(bucket['total'])}</td>"
            f"<td class='num'>{_fmt(bucket['local'])}</td>"
            f"<td class='num'>{_fmt(bucket['share'])}%</td></tr>"
            for currency, bucket in sorted(totals["by_currency"].items())
        )
        body = f"""
<h1>العمالة المحلية — Local labor allocation</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>زي ما هو منصوص في PCC، المقاول يخصص مش أقل من 30% من
تكلفة العمالة الكلية في العقد لتشغيل أفراد محليين (عمالة
محلية) بمهارات وخبرة مناسبة (GCC 9.4.1). نسبة PCC بتتكتب
من PCC ومفيش قيمة افتراضية، والنسبة المحلية والعجز
بيتحسبوا ومبيتكتبوش، وكل عملة لوحدها، وفترة واقفة متداخلة
في نفس العملة بتترفض عشان نفس تكلفة العمالة ماتتحسبش
مرتين. المصدر: World Bank SPD Small Works GCC 9.4.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(As stated in the PCC, the Contractor shall allocate not less
than 30% of the total labor cost under the contract to the
employment of local Contractor's Personnel.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>محققة Meeting</th>
<th>تحت المطلوب Below</th><th>مهرة Skilled</th>
<th>نصف مهرة Semi-skilled</th><th>غير مهرة Unskilled</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["meeting"]}</td>
<td class='num'>{totals["below"]}</td>
<td class='num'>{totals["skilled"]}</td>
<td class='num'>{totals["semi_skilled"]}</td>
<td class='num'>{totals["unskilled"]}</td></tr></table>
<table><tr><th>العملة Currency</th>
<th>تكلفة العمالة الكلية Total labor cost</th>
<th>المحلية Local</th><th>النسبة المحلية Local share</th></tr>
{currency_rows}</table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات — no local labor periods yet.</p>"}
<div class='card'><h2>فترة جديدة — New local labor period</h2>
<form method='post' action='/contracts/{contract_id}/local-labor'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>بداية الفترة Period start *</label>
<input name='period_start' placeholder='YYYY-MM-DD' required></div>
<div><label>نهاية الفترة Period end *</label>
<input name='period_end' placeholder='YYYY-MM-DD' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
{_figure_inputs()}
</div>
<button>سجل — Record local labor period</button></form></div>"""
        return page("العمالة المحلية", body)

    def _local_labor_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} —
{esc(row["period_start"])} to {esc(row["period_end"])}</h2>
<p>محلي Local {esc(row["local_labor_cost"])} من كلية of total
{esc(row["total_labor_cost"])} {esc(row["currency"])} =
{_fmt(local_share(row))}% | PCC {esc(row["pcc_percent"])}% |
عجز Shortfall {_fmt(local_shortfall(row))} {esc(row["currency"])}<br>
محليين Local headcounts: مهرة skilled {row["skilled"]}،
نصف مهرة semi-skilled {row["semi_skilled"]}،
غير مهرة unskilled {row["unskilled"]}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(local_labor_standing(row))}</strong></p>
<form method='post' action='/local-labor/{row["id"]}/correct'>
<div class='grid'>
{_figure_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الأرقام — Correct figures</button></form>
<form method='post' action='/local-labor/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_local_labor(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_local_labor(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/local-labor")
        self.store.audit(contract_id, "local_labor", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/local-labor")

    def local_labor_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_local_labor(entry_id)
        if not row:
            return error_page(["local labor entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_local_labor(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_local_labor_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown local labor action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/local-labor")
        self.store.audit(row["contract_id"], f"local_labor_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/local-labor")
