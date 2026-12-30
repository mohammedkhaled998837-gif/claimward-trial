"""Variation rate basis register page (SPD GCC 42.6)."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..store_variation_rate_buildup import KINDS, component_amount
from ..store_variation_rates import CAUSES, ENTRY_FIELDS, variation_rates_standing
from .common import (
    Form,
    PageHost,
    Response,
    _first,
    _safe_csv_cell,
    error_page,
    esc,
    page,
    redirect,
)

_FIELDS = ENTRY_FIELDS
_BASIS_FIELDS = _FIELDS[2:]


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _basis_inputs() -> str:
    return f"""
<div><label>أساس السعر Rate basis *</label>
<select name='basis_state' required>
<option value=''>اختر — choose</option>
<option value='boq_rate'>سعر المقايسة — BOQ rate used</option>
<option value='new_rates'>أسعار جديدة — new rates quoted</option>
</select></div>
<div><label>بند المقايسة BOQ item</label><input name='boq_item'></div>
<div><label>رأي مدير المشروع Project Manager opinion</label>
<input name='pm_opinion'></div>
<div><label>سبب الأسعار الجديدة New-rates cause</label>
<select name='cause'><option value=''>اختر — choose</option>{_options(CAUSES)}</select></div>
<div><label>مرجع التسعيرة Quotation reference</label>
<input name='quotation_reference'></div>
<div><label>الكمية Quantity *</label><input name='quantity' required></div>
<div><label>الوحدة Unit *</label><input name='unit' required></div>
<div><label>السعر Rate *</label><input name='rate' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>"""


def _component_inputs() -> str:
    return f"""
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>{_options(KINDS)}</select></div>
<div><label>الوصف Description *</label><input name='description' required></div>
<div><label>الكمية لكل وحدة Quantity per unit *</label>
<input name='quantity_per_unit' required></div>
<div><label>الوحدة Unit *</label><input name='unit' required></div>
<div><label>سعر الوحدة Unit rate *</label><input name='unit_rate' required></div>"""


class VariationRatesMixin(PageHost):
    def variation_rates_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_variation_rates(contract_id)
        totals = self.store.variation_rates_totals(contract_id)
        blocks = [self._variation_rates_block(row) for row in rows]
        values = ", ".join(f"{amount} {code}" for code, amount in sorted(totals["value_by_currency"].items()))
        body = f"""
<h1>أساس أسعار التغييرات — Variation rate basis</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>لو شغل التغيير مطابق لوصف بند في المقايسة، وفي رأي مدير
المشروع الكمية فوق حد البند 41.1 أو التوقيت مش بيغيّروا تكلفة
الوحدة، سعر المقايسة هو اللي بيتحسب بيه قيمة التغيير. ولو
تكلفة الوحدة بتتغير، أو طبيعة الشغل أو توقيته مش مطابقين
لبنود المقايسة، التسعيرة بتبقى بأسعار جديدة للبنود المعنية.
الأساس بيتختار صراحة من غير افتراضي، والكمية والسعر أرقام
موجبة بعملة مسماة والقيمة كمية في سعر، والإجماليات لكل عملة
لوحدها ومابتتخلطش.
المصدر: World Bank SPD Small Works GCC 42.6
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(If the Variation work corresponds to a BOQ item description and,
in the Project Manager's opinion, quantity above the GCC 41.1
limit or timing do not change unit cost, the BOQ rate values the
Variation; if unit cost changes, or nature or timing do not
correspond with BOQ items, the quotation is in new rates,
GCC 42.6.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>سعر مقايسة BOQ rate</th>
<th>أسعار جديدة New rates</th><th>القيمة Value</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["boq_rate"]}</td>
<td class='num'>{totals["new_rates"]}</td>
<td class='num'>{esc(values)}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش قرارات أسعار تغييرات — no variation rate decisions yet.</p>"}
<div class='card'><h2>قرار جديد — New decision</h2>
<form method='post' action='/contracts/{contract_id}/variation-rates'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>التغيير Variation *</label><input name='variation' required></div>
{_basis_inputs()}
</div>
<button>سجل — Record decision</button></form></div>"""
        return page("أساس أسعار التغييرات", body)

    def _variation_rates_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["variation"])}</h2>
<p>الأساس Basis: {esc(row["basis_state"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(variation_rates_standing(row))}</strong></p>
{self._buildup_block(row)}
<form method='post' action='/variation-rates/{row["id"]}/correct'>
<div class='grid'>
{_basis_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الأساس — Correct basis</button></form>
<form method='post' action='/variation-rates/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_variation_rates(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_variation_rates(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/variation-rates")
        self.store.audit(contract_id, "variation_rates", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/variation-rates")

    def variation_rates_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_variation_rates(entry_id)
        if not row:
            return error_page(["variation rate entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_BASIS_FIELDS, "reason")}
                self.store.correct_variation_rates(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_variation_rates_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown variation rates action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/variation-rates")
        self.store.audit(row["contract_id"], f"variation_rates_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/variation-rates")

    def _buildup_block(self, row: dict[str, Any]) -> str:
        totals = self.store.rate_buildup_totals(row["id"])
        lines = []
        for comp in self.store.list_rate_components(row["id"]):
            action = "cancel" if comp["status"] == "standing" else "restore"
            label = "الغِ المكون — Cancel" if action == "cancel" else "استرجع المكون — Restore"
            lines.append(
                f"<tr><td>{esc(comp['kind'])}</td><td>{esc(comp['description'])}</td>"
                f"<td class='num'>{esc(comp['quantity_per_unit'])} {esc(comp['unit'])}</td>"
                f"<td class='num'>{esc(comp['unit_rate'])}</td>"
                f"<td class='num'>{component_amount(comp)}</td>"
                f"<td>{esc(comp['status'])}</td>"
                f"<td><form method='post' action='/rate-components/{comp['id']}/{action}'>"
                f"<input name='reason' placeholder='السبب Reason' required>"
                f"<button class='secondary'>{label}</button></form>"
                f"<form method='post' action='/rate-components/{comp['id']}/correct'>"
                f"<div class='grid'>{_component_inputs()}"
                f"<div><label>سبب التصحيح Reason *</label>"
                f"<input name='reason' required></div></div>"
                f"<button class='secondary'>صحح المكون — Correct component</button>"
                f"</form></td></tr>"
            )
        by_kind = "، ".join(f"{kind} {amount}" for kind, amount in sorted(totals["by_kind"].items()))
        return f"""
<h3>تحليل السعر — Rate build-up</h3>
<p>مكونات واقفة Standing components: {totals["standing"]} ({esc(by_kind)})<br>
سعر التحليل Build-up rate: <strong>{totals["buildup_rate"]}</strong>
{esc(totals["currency"])}/{esc(totals["unit"])}<br>
السعر المسعّر Quoted rate: {totals["quoted_rate"]}؛
الفرق Difference (quoted − build-up): <strong>{totals["difference"]}</strong><br>
القيمة بسعر التحليل Value at build-up: {totals["value_at_buildup"]}؛
القيمة المسعّرة Quoted value: {totals["quoted_value"]} {esc(totals["currency"])}</p>
<table><tr><th>النوع Kind</th><th>الوصف Description</th>
<th>لكل وحدة Per unit</th><th>سعر الوحدة Unit rate</th><th>المبلغ Amount</th>
<th>الحالة Status</th><th></th></tr>
{"".join(lines) or "<tr><td colspan='7'>لسه مفيش مكونات — no components yet.</td></tr>"}
</table>
<form method='post' action='/variation-rates/{row["id"]}/components'>
<div class='grid'>{_component_inputs()}</div>
<button class='secondary'>ضيف مكون — Add component</button></form>
<p><a href='/contracts/{row["contract_id"]}/variation-rates/buildup.csv'>
تصدير تحليل الأسعار CSV — Build-up CSV</a></p>"""

    def create_rate_component(self, entry_id: int, form: Form) -> Response:
        row = self.store.get_variation_rates(entry_id)
        if not row:
            return error_page(["variation rate entry not found"], status=404)
        fields = {k: _first(form, k) for k in ("kind", "description", "quantity_per_unit", "unit", "unit_rate")}
        try:
            self.store.create_rate_component(entry_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/variation-rates")
        self.store.audit(row["contract_id"], "rate_component", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/variation-rates")

    def rate_component_action(self, component_id: int, form: Form, action: str) -> Response:
        comp = self.store.get_rate_component(component_id)
        if not comp:
            return error_page(["rate component not found"], status=404)
        try:
            if action == "correct":
                fields = {
                    k: _first(form, k)
                    for k in (
                        "kind",
                        "description",
                        "quantity_per_unit",
                        "unit",
                        "unit_rate",
                        "reason",
                    )
                }
                self.store.correct_rate_component(component_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_rate_component_status(component_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown rate component action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{comp['contract_id']}/variation-rates")
        self.store.audit(comp["contract_id"], f"rate_component_{action}", comp["description"])
        return redirect(f"/contracts/{comp['contract_id']}/variation-rates")

    def variation_rate_buildup_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "reference",
                "variation",
                "kind",
                "description",
                "quantity_per_unit",
                "unit",
                "unit_rate",
                "amount",
                "status",
                "buildup_rate",
                "quoted_rate",
                "difference",
                "currency",
            ]
        )
        for row in self.store.list_variation_rates(contract_id):
            totals = self.store.rate_buildup_totals(row["id"])
            for comp in self.store.list_rate_components(row["id"]):
                writer.writerow(
                    [
                        _safe_csv_cell(row["reference"]),
                        _safe_csv_cell(row["variation"]),
                        comp["kind"],
                        _safe_csv_cell(comp["description"]),
                        comp["quantity_per_unit"],
                        _safe_csv_cell(comp["unit"]),
                        comp["unit_rate"],
                        component_amount(comp),
                        comp["status"],
                        totals["buildup_rate"],
                        totals["quoted_rate"],
                        totals["difference"],
                        _safe_csv_cell(row["currency"]),
                    ]
                )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": (f"attachment; filename=variation-rate-buildup-{contract_id}.csv")},
        )
