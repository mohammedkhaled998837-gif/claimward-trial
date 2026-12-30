"""Compensation events register page (SPD GCC 46.1-46.4)."""

from __future__ import annotations

from typing import Any

from ..store_compensation_events import (
    _COLUMNS,
    DECISIONS,
    EARLY_WARNING,
    EFFECTS,
    EVENT_KINDS,
    FORECAST_BASES,
    compensation_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ("reference", "kind", "event_date", "description") + _COLUMNS

_MUTABLE = _FIELDS[4:]


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _mutable_inputs() -> str:
    return f"""
<div><label>الأثر Effect *</label>
<select name='effect' required>
<option value=''>اختر — choose</option>{_options(EFFECTS)}</select></div>
<div><label>الإنذار المبكر Early warning *</label>
<select name='early_warning' required>
<option value=''>اختر — choose</option>{_options(EARLY_WARNING)}</select></div>
<div><label>مرجع الإنذار Warning reference</label>
<input name='warning_reference'></div>
<div><label>تاريخ الإنذار Warning date</label>
<input name='warning_date' type='date'></div>
<div><label>أساس التوقع Forecast basis *</label>
<select name='forecast_basis' required>
<option value=''>اختر — choose</option>{_options(FORECAST_BASES)}</select></div>
<div><label>مرجع التوقع Forecast reference</label>
<input name='forecast_reference'></div>
<div><label>قرار مدير المشروع PM decision *</label>
<select name='decision' required>
<option value=''>اختر — choose</option>{_options(DECISIONS)}</select></div>
<div><label>مرجع القرار Decision reference</label>
<input name='decision_reference'></div>
<div><label>تاريخ القرار Decision date</label>
<input name='decision_date' type='date'></div>
<div><label>زيادة السعر Price increase</label>
<input name='price_increase'></div>
<div><label>العملة Currency</label><input name='currency'></div>
<div><label>أيام التمديد Extension days</label>
<input name='extension_days'></div>"""


class CompensationEventsMixin(PageHost):
    def compensation_events_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_compensation_events(contract_id)
        totals = self.store.compensation_event_totals(contract_id)
        blocks = [self._compensation_block(row) for row in rows]
        increases = (
            "; ".join(
                f"{esc(currency)} {esc(format(amount, 'f'))}"
                for currency, amount in sorted(totals["increase_by_currency"].items())
            )
            or "—"
        )
        body = f"""
<h1>أحداث التعويض — Compensation events</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>أحداث التعويض مذكورة في GCC 46.1 (أ)–(ك): مفيش دخول للموقع
في ميعاده، تعديل جدول المقاولين الآخرين، تأخير بأمر مدير
المشروع أو رسومات ومواصفات وتعليمات متأخرة، كشف واختبارات من
غير عيوب، عدم اعتماد مقاول باطن من غير سبب معقول، ظروف أرض
أصعب بكتير، تعليمات لحالة غير متوقعة من صاحب العمل أو شغل
إضافي للسلامة، غيرنا بره مواعيد وقيود العقد، تأخير الدفعة
المقدمة، آثار مخاطر صاحب العمل، وتأخير شهادة الإتمام. لو
الحدث هيعمل تكلفة إضافية أو هيمنع الإتمام في التاريخ المقصود،
سعر العقد يزيد و/أو التاريخ يمتد، ومدير المشروع يقرر هل
وبقد إيه (GCC 46.2). التقييم بعد ما المقاول يقدم معلومات أثر
الحدث على التكلفة المتوقعة، ولو توقعه غير معقول توقع مدير
المشروع هو الأساس (GCC 46.3). ومفيش تعويض على قد ما مصالح
صاحب العمل اتضررت من عدم الإنذار المبكر أو عدم التعاون
(GCC 46.4).
المصدر: World Bank SPD Small Works GCC 46.1-46.4
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Compensation Events are listed in GCC 46.1(a)-(k). If one would
cause additional cost or prevent completion before the Intended
Completion Date, the Contract Price is increased and/or the date
extended, as the Project Manager decides. Assessment follows the
Contractor's forecast-cost information; no compensation to the
extent the Employer's interests are adversely affected by no early
warning or no cooperation.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتقررت Decided</th>
<th>لسه Pending</th><th>من غير إنذار No warning</th>
<th>تكلفة ووقت Cost+time</th><th>تكلفة Cost</th>
<th>وقت Time</th><th>لا ده ولا ده Neither</th>
<th>زيادة السعر Price increase</th>
<th>أيام التمديد Extension days</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["decided"]}</td>
<td class='num'>{totals["pending"]}</td>
<td class='num'>{totals["warning_not_given"]}</td>
<td class='num'>{totals["cost_and_time"]}</td>
<td class='num'>{totals["cost_only"]}</td>
<td class='num'>{totals["time_only"]}</td>
<td class='num'>{totals["neither"]}</td>
<td class='num'>{increases}</td>
<td class='num'>{totals["extension_days"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش أحداث — no compensation events yet.</p>"}
<div class='card'><h2>حدث جديد — New compensation event</h2>
<form method='post' action='/contracts/{contract_id}/compensation-events'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>{_options(EVENT_KINDS)}
</select></div>
<div><label>تاريخ الحدث Event date *</label>
<input name='event_date' type='date' required></div>
<div><label>الوصف Description *</label>
<input name='description' required></div>
{_mutable_inputs()}
</div>
<button>سجل الحدث — Record compensation event</button></form></div>"""
        return page("أحداث التعويض", body)

    def _compensation_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>حدث Event {esc(row["reference"])} — {esc(row["description"])}</h2>
<p>{esc(row["event_date"])} | {esc(EVENT_KINDS[row["kind"]])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(compensation_standing(row))}</strong></p>
<form method='post' action='/compensation-events/{row["id"]}/correct'>
<div class='grid'>
{_mutable_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الحدث — Correct event</button></form>
<form method='post' action='/compensation-events/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_compensation_event(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_compensation_event(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/compensation-events")
        self.store.audit(contract_id, "compensation_event", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/compensation-events")

    def compensation_event_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_compensation_event(entry_id)
        if not row:
            return error_page(["compensation event entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_MUTABLE, "reason")}
                self.store.correct_compensation_event(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_compensation_event_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown compensation event action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/compensation-events")
        self.store.audit(row["contract_id"], f"compensation_event_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/compensation-events")
