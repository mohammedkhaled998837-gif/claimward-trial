"""Supply of water register page (SPD GCC 9.4.9)."""

from __future__ import annotations

from typing import Any

from ..store_water_supply import ENTRY_FIELDS, WATER_KINDS, water_supply_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = (
    "supply_state",
    "provided_date",
    "quantity",
    "unit",
    "reason",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class WaterSupplyMixin(PageHost):
    def water_supply_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_water_supply(contract_id)
        totals = self.store.water_supply_totals(contract_id)
        blocks = [self._water_supply_block(row) for row in rows]
        quantities = (
            "; ".join(f"{esc(amount)} {esc(unit)}" for unit, amount in totals["quantity_by_unit"].items()) or "—"
        )
        body = f"""
<h1>إمداد المياه — Supply of water</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول لازم، مع مراعاة الظروف المحلية، يوفر في الموقع
إمداد كافي من مياه الشرب والمياه الأخرى لاستخدام أفراد
المقاول (GCC 9.4.9). كل سجل نقطة إمداد واحدة: النوع مختار
صراحة من كلمتي البند من غير افتراضي، والمصدر والمكان
والظروف المحلية المراعاة مكتوبين زي ما هم من غير اختراع.
حالة الإمداد مختارة صراحة: اتوفر بتاريخ وكمية موجبة
ووحدة مسمّاة، أو لسه ما اتوفرش وبيتمسّى كده ومفيش كمية
بتتخترع لمعنى «كافي». الكميات المتوفرة بتتجمع لكل وحدة
لوحدها من غير خلط.
المصدر: World Bank SPD Small Works GCC 9.4.9
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall, having regard to local conditions,
provide on the Site an adequate supply of drinking and other
water for the use of the Contractor's Personnel, GCC 9.4.9.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتوفرت Provided</th>
<th>لسه ما اتوفرتش Not yet provided</th>
<th>شرب Drinking</th><th>أخرى Other</th>
<th>الكمية المتوفرة Provided quantity</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["provided"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["drinking"]}</td>
<td class='num'>{totals["other"]}</td>
<td class='num'>{quantities}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش نقاط إمداد — no supply points yet.</p>"}
<div class='card'><h2>نقطة إمداد جديدة — New supply point</h2>
<form method='post' action='/contracts/{contract_id}/water-supply'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>{_options(WATER_KINDS)}
</select></div>
<div><label>المصدر Source *</label><input name='source' required></div>
<div><label>المكان Place *</label><input name='place' required></div>
<div><label>الظروف المحلية Local conditions *</label>
<input name='local_conditions' required></div>
<div><label>حالة الإمداد Supply state *</label>
<select name='supply_state' required>
<option value=''>اختر — choose</option>
<option value='provided'>اتوفر — provided</option>
<option value='not_yet'>لسه ما اتوفرش — not yet provided</option></select></div>
<div><label>تاريخ التوفير Provided date</label>
<input name='provided_date' type='date'></div>
<div><label>الكمية Quantity</label><input name='quantity'></div>
<div><label>الوحدة Unit</label><input name='unit'></div>
</div>
<button>سجل نقطة الإمداد — Record supply point</button></form></div>"""
        return page("إمداد المياه", body)

    def _water_supply_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>نقطة إمداد Supply point {esc(row["reference"])} — {esc(row["source"])}</h2>
<p>النوع Kind: {esc(WATER_KINDS[row["kind"]])} |
{esc(row["place"])}<br>
الظروف المحلية Local conditions: {esc(row["local_conditions"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(water_supply_standing(row))}</strong></p>
<form method='post' action='/water-supply/{row["id"]}/correct'>
<div class='grid'>
<div><label>حالة الإمداد Supply state *</label>
<select name='supply_state' required>
<option value=''>اختر — choose</option>
<option value='provided'>اتوفر — provided</option>
<option value='not_yet'>لسه ما اتوفرش — not yet provided</option></select></div>
<div><label>تاريخ التوفير Provided date</label>
<input name='provided_date' type='date'></div>
<div><label>الكمية Quantity</label><input name='quantity'></div>
<div><label>الوحدة Unit</label><input name='unit'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح حالة الإمداد — Correct supply state</button></form>
<form method='post' action='/water-supply/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_water_supply(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_water_supply(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/water-supply")
        self.store.audit(contract_id, "water_supply", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/water-supply")

    def water_supply_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_water_supply(entry_id)
        if not row:
            return error_page(["water supply entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_water_supply(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_water_supply_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown water supply action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/water-supply")
        self.store.audit(row["contract_id"], f"water_supply_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/water-supply")
