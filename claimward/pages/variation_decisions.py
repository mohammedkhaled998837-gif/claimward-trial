"""Variation decision register page (SPD GCC 42.3-42.4)."""

from __future__ import annotations

from typing import Any

from ..store_variation_decisions import (
    _COLUMNS,
    COMPENSATION_STATES,
    ORDER_STATES,
    PATHS,
    variation_decision_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ("reference", "variation", "decision_date") + _COLUMNS

_CORRECT_FIELDS = _FIELDS[3:] + ("reason",)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _decision_inputs() -> str:
    return f"""
<div><label>المسار Path *</label>
<select name='path' required>
<option value=''>اختر — choose</option>{_options(PATHS)}
</select></div>
<div><label>مرجع التسعيرة Quotation reference</label>
<input name='quotation_reference'></div>
<div><label>مبلغ التسعيرة Quotation amount</label>
<input name='quotation_amount'></div>
<div><label>العملة Currency</label><input name='currency'></div>
<div><label>حالة الأمر Order state</label>
<select name='order_state'>
<option value=''>اختر — choose</option>{_options(ORDER_STATES)}
</select></div>
<div><label>مرجع الأمر Order reference</label>
<input name='order_reference'></div>
<div><label>تاريخ الأمر Order date</label>
<input name='order_date' type='date'></div>
<div><label>تغيّر توقّع مدير المشروع Forecast change</label>
<input name='forecast_amount'></div>
<div><label>أساس التوقّع Forecast basis</label>
<input name='forecast_basis'></div>
<div><label>سبب الاستعجال Urgency reason</label>
<input name='urgency_reason'></div>
<div><label>حدث التعويض Compensation Event</label>
<select name='compensation_state'>
<option value=''>اختر — choose</option>{_options(COMPENSATION_STATES)}
</select></div>
<div><label>مرجع حدث التعويض Compensation reference</label>
<input name='compensation_reference'></div>"""


class VariationDecisionsMixin(PageHost):
    def variation_decisions_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_variation_decisions(contract_id)
        totals = self.store.variation_decision_totals(contract_id)
        blocks = [self._decision_block(row) for row in rows]
        quotations = "; ".join(
            f"{esc(currency)} {esc(str(amount))}"
            for currency, amount in sorted(totals["quotation_by_currency"].items())
        )
        forecasts = "; ".join(
            f"{esc(currency)} {esc(str(amount))}" for currency, amount in sorted(totals["forecast_by_currency"].items())
        )
        body = f"""
<h1>قرارات التغييرات — Variation decisions</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>لو تسعيرة المقاول غير معقولة، مدير المشروع يقدر يطلب
التغيير ويغيّر سعر العقد على أساس توقّعه هو لآثار التغيير
على تكاليف المقاول (GCC 42.3). ولو مدير المشروع قرر إن
استعجال تغيير الشغل هيمنع تقديم تسعيرة ودراستها من غير
تأخير الشغل، مفيش تسعيرة تتقدم والتغيير يتعامل كحدث تعويض
Compensation Event (GCC 42.4). المسار بيتختار صراحة من غير
افتراضي، و«لسه ما اتطلبش» و«حدث التعويض لسه ما اتسجلش»
بيتمسّوا ضد بندهم.
المصدر: World Bank SPD Small Works GCC 42.3-42.4
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(If the Contractor's quotation is unreasonable, the Project
Manager may order the Variation and make a change to the
Contract Price based on his own forecast of the effects of
the Variation on the Contractor's costs, GCC 42.3; if urgency
would prevent a quotation being given and considered without
delaying the work, no quotation shall be given and the
Variation shall be treated as a Compensation Event,
GCC 42.4.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>غير معقولة Unreasonable</th>
<th>مستعجل Urgent</th><th>اتطلب Ordered</th>
<th>لسه Not ordered</th><th>حدث اتسجل Recorded</th>
<th>لسه Not yet recorded</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["unreasonable_quotation"]}</td>
<td class='num'>{totals["urgent_no_quotation"]}</td>
<td class='num'>{totals["ordered"]}</td>
<td class='num'>{totals["not_ordered"]}</td>
<td class='num'>{totals["compensation_recorded"]}</td>
<td class='num'>{totals["compensation_not_yet"]}</td></tr></table>
<p>التسعيرات بالعملة Quotations by currency: {quotations or "—"}<br>
تغيّرات التوقّع بالعملة Forecast changes by currency:
{forecasts or "—"}</p></div>
{"".join(blocks) or "<p>لسه مفيش قرارات تغيير — no variation decisions yet.</p>"}
<div class='card'><h2>قرار تغيير جديد — New variation decision</h2>
<form method='post' action='/contracts/{contract_id}/variation-decisions'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>التغيير Variation *</label><input name='variation' required></div>
<div><label>تاريخ القرار Decision date *</label>
<input name='decision_date' type='date' required></div>
{_decision_inputs()}
</div>
<button>سجل — Record decision</button></form></div>"""
        return page("قرارات التغييرات", body)

    def _decision_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["variation"])}</h2>
<p>تاريخ القرار Decision date: {esc(row["decision_date"])}<br>
المسار Path: {esc(PATHS.get(row["path"], row["path"]))}<br>
التسعيرة Quotation: {esc(row["quotation_reference"])}
{esc(row["quotation_amount"])} {esc(row["currency"])}<br>
الأمر Order:
{esc(ORDER_STATES.get(row["order_state"], row["order_state"]))}
{esc(row["order_date"])} {esc(row["order_reference"])}<br>
تغيّر التوقّع Forecast change: {esc(row["forecast_amount"])}
{esc(row["currency"])} — {esc(row["forecast_basis"])}<br>
الاستعجال Urgency: {esc(row["urgency_reason"])}<br>
حدث التعويض Compensation Event:
{esc(COMPENSATION_STATES.get(row["compensation_state"], row["compensation_state"]))}
{esc(row["compensation_reference"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(variation_decision_standing(row))}</strong></p>
<form method='post' action='/variation-decisions/{row["id"]}/correct'>
<div class='grid'>
{_decision_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المسار — Correct path</button></form>
<form method='post' action='/variation-decisions/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_variation_decision(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_variation_decision(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/variation-decisions")
        self.store.audit(contract_id, "variation_decision", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/variation-decisions")

    def variation_decision_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_variation_decision(entry_id)
        if not row:
            return error_page(["variation decision entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_variation_decision(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_variation_decision_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown variation decision action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/variation-decisions")
        self.store.audit(row["contract_id"], f"variation_decision_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/variation-decisions")
