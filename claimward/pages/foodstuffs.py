"""Supply of foodstuffs register page (SPD GCC 9.4.8)."""

from __future__ import annotations

from typing import Any

from ..store_foodstuffs import SUPPLY_STATES, foodstuffs_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "specification_reference",
    "food_description",
    "personnel_group",
    "place",
    "supplier",
    "start_date",
    "end_date",
    "supply_state",
    "arranged_date",
    "unit",
    "price_amount",
    "currency",
)
_SUPPLY_FIELDS = ("supply_state", "arranged_date", "unit", "price_amount", "currency")


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _supply_inputs() -> str:
    return f"""
<div><label>حالة التوريد Supply state *</label>
<select name='supply_state' required>
<option value=''>اختر — choose</option>{_options(SUPPLY_STATES)}
</select></div>
<div><label>تاريخ الترتيب Arranged date</label>
<input name='arranged_date' type='date'></div>
<div><label>الوحدة Unit</label><input name='unit'></div>
<div><label>السعر Price</label><input name='price_amount'></div>
<div><label>العملة Currency</label><input name='currency'></div>"""


class FoodstuffsMixin(PageHost):
    def foodstuffs_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_foodstuffs(contract_id)
        totals = self.store.foodstuffs_totals(contract_id)
        blocks = [self._foodstuffs_block(row) for row in rows]
        body = f"""
<h1>توريد الأغذية — Supply of foodstuffs</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول يرتّب توفير كمية كافية من الغذاء المناسب زي ما هو
منصوص في المواصفات وبأسعار معقولة لأفراد المقاول. مرجع
المواصفات والغذاء المنصوص بيتكتبوا زي ما هم ومفيش محتوى
مواصفات بيتخترع، وحالة التوريد بتتختار صراحة من غير افتراضي:
اترتبت بتاريخها ووحدتها وسعرها Decimal بعملة مسماة، أو لسه ما
اترتبتش وبتتمسّى كده. البرنامج مايحكمش على سعر إنه معقول أو
لأ؛ البند مافيهوش رقم ومفيش رقم بيتخترع.
المصدر: World Bank SPD Small Works GCC 9.4.8
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall arrange for the provision of a sufficient
supply of suitable food as may be stated in the Specification at
reasonable prices for the Contractor's Personnel, GCC 9.4.8.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اترتبت Arranged</th>
<th>لسه Not yet arranged</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["arranged"]}</td>
<td class='num'>{totals["not_yet"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش توريد أغذية — no foodstuffs supply yet.</p>"}
<div class='card'><h2>ترتيب جديد — New food supply</h2>
<form method='post' action='/contracts/{contract_id}/foodstuffs'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>مرجع المواصفات Specification reference *</label>
<input name='specification_reference' required></div>
<div><label>وصف الغذاء Food description *</label>
<input name='food_description' required></div>
<div><label>مجموعة الأفراد Personnel group *</label>
<input name='personnel_group' required></div>
<div><label>المكان Place *</label><input name='place' required></div>
<div><label>المورّد Supplier *</label><input name='supplier' required></div>
<div><label>تاريخ البدء Start date *</label>
<input name='start_date' type='date' required></div>
<div><label>تاريخ الانتهاء End date</label>
<input name='end_date' type='date'></div>
{_supply_inputs()}
</div>
<button>سجل — Record supply</button></form></div>"""
        return page("توريد الأغذية", body)

    def _foodstuffs_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["food_description"])}</h2>
<p>{esc(row["specification_reference"])} | {esc(row["personnel_group"])}<br>
المكان Place: {esc(row["place"])} | المورّد Supplier: {esc(row["supplier"])}<br>
من From: {esc(row["start_date"])} | إلى To:
{esc(row["end_date"] or "-")}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(foodstuffs_standing(row))}</strong></p>
<form method='post' action='/foodstuffs/{row["id"]}/correct'>
<div class='grid'>
{_supply_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح التوريد — Correct supply</button></form>
<form method='post' action='/foodstuffs/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_foodstuffs(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_foodstuffs(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/foodstuffs")
        self.store.audit(contract_id, "foodstuffs", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/foodstuffs")

    def foodstuffs_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_foodstuffs(entry_id)
        if not row:
            return error_page(["foodstuffs entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_SUPPLY_FIELDS, "reason")}
                self.store.correct_foodstuffs(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_foodstuffs_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown foodstuffs action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/foodstuffs")
        self.store.audit(row["contract_id"], f"foodstuffs_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/foodstuffs")
