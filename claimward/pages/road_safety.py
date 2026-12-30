"""Road safety register page (SPD GCC 9.3)."""

from __future__ import annotations

from typing import Any

from ..store_road_safety import ENTRY_FIELDS, INCIDENT_FORMS, road_safety_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = (
    "monitoring_state",
    "monitoring_date",
    "monitoring_findings",
    "resolution_state",
    "resolution_date",
    "resolution_measure",
    "reason",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class RoadSafetyMixin(PageHost):
    def road_safety_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_road_safety(contract_id)
        totals = self.store.road_safety_totals(contract_id)
        blocks = [self._road_safety_block(row) for row in rows]
        body = f"""
<h1>سلامة الطرق — Road safety</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول بياخد كل إجراءات السلامة اللازمة عشان يمنع الوقائع
وإصابات أي طرف تالت المرتبطة باستخدام المعدات، لو فيه، على الطرق
العامة أو أي بنية تحتية عامة تانية. وبيتابع وقائع وحوادث سلامة
الطرق عشان يحدد مشاكل السلامة السلبية ويحط وينفذ الإجراءات
اللازمة لحلها (GCC 9.3). كل سجل استخدام معدات واحد على طريق عام:
المعدات والطريق أو المكان والأطراف التالتة المعرضة وإجراء السلامة
مكتوبين زي ما هم. حالة المتابعة مختارة صراحة: اتتابعت بتاريخ
ونتيجة، أو لسه ما اتتابعتش وبتتمسّى كده ومفيش فترة متابعة
بتتخترع. وحالة الواقعة مختارة صراحة: مفيش، أو حصلت بصورتها من
كلمتي البند (واقعة أو حادثة) وتاريخها ووصفها، وحالة الحل مختارة
صراحة: اتنفذ بتاريخه وإجرائه، أو لسه ما اتنفذش وبيتمسّى ضد البند.
المصدر: World Bank SPD Small Works GCC 9.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall take all necessary safety measures to avoid
incidents and injuries to any third party associated with the use
of Equipment on public roads or other public infrastructure, and
shall monitor road safety incidents and accidents and establish
and implement necessary measures to resolve them, GCC 9.3.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتتابعت Monitored</th>
<th>لسه ما اتتابعتش Not yet monitored</th>
<th>وقائع Incidents</th><th>مفيش واقعة No incident</th>
<th>اتحلّت Resolved</th><th>لسه ما اتحلّتش Unresolved</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["monitored"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["incidents"]}</td>
<td class='num'>{totals["none"]}</td>
<td class='num'>{totals["resolved"]}</td>
<td class='num'>{totals["unresolved"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش استخدامات معدات — no equipment uses yet.</p>"}
<div class='card'><h2>استخدام معدات جديد — New equipment use</h2>
<form method='post' action='/contracts/{contract_id}/road-safety'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>المعدات Equipment *</label><input name='equipment' required></div>
<div><label>الطريق أو المكان Road or place *</label><input name='road_place' required></div>
<div><label>الأطراف التالتة Third parties *</label><input name='third_parties' required></div>
<div><label>إجراء السلامة Safety measure *</label>
<input name='safety_measure' required></div>
<div><label>تاريخ السريان Effective date *</label>
<input name='effective_date' type='date' required></div>
<div><label>حالة المتابعة Monitoring state *</label>
<select name='monitoring_state' required>
<option value=''>اختر — choose</option>
<option value='monitored'>اتتابعت — monitored</option>
<option value='not_yet'>لسه ما اتتابعتش — not yet monitored</option></select></div>
<div><label>تاريخ المتابعة Monitoring date</label>
<input name='monitoring_date' type='date'></div>
<div><label>نتيجة المتابعة Monitoring findings</label><input name='monitoring_findings'></div>
<div><label>حالة الواقعة Incident state *</label>
<select name='incident_state' required>
<option value=''>اختر — choose</option>
<option value='none'>مفيش — none</option>
<option value='occurred'>حصلت — occurred</option></select></div>
<div><label>صورة الواقعة Incident form</label>
<select name='incident_form'>
<option value=''>اختر — choose</option>{_options(INCIDENT_FORMS)}
</select></div>
<div><label>تاريخ الواقعة Incident date</label>
<input name='incident_date' type='date'></div>
<div><label>وصف الواقعة Incident description</label><input name='incident_description'></div>
<div><label>حالة الحل Resolution state</label>
<select name='resolution_state'>
<option value=''>اختر — choose</option>
<option value='implemented'>اتنفذ — implemented</option>
<option value='not_yet'>لسه ما اتنفذش — not yet implemented</option></select></div>
<div><label>تاريخ الحل Resolution date</label>
<input name='resolution_date' type='date'></div>
<div><label>إجراء الحل Resolution measure</label><input name='resolution_measure'></div>
</div>
<button>سجل الاستخدام — Record equipment use</button></form></div>"""
        return page("سلامة الطرق", body)

    def _road_safety_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>استخدام Use {esc(row["reference"])} — {esc(row["equipment"])}</h2>
<p>{esc(row["road_place"])} | أطراف تالتة Third parties:
{esc(row["third_parties"])}<br>
إجراء السلامة Safety measure: {esc(row["safety_measure"])}<br>
ساري من Effective: {esc(row["effective_date"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(road_safety_standing(row))}</strong></p>
<form method='post' action='/road-safety/{row["id"]}/correct'>
<div class='grid'>
<div><label>حالة المتابعة Monitoring state *</label>
<select name='monitoring_state' required>
<option value=''>اختر — choose</option>
<option value='monitored'>اتتابعت — monitored</option>
<option value='not_yet'>لسه ما اتتابعتش — not yet monitored</option></select></div>
<div><label>تاريخ المتابعة Monitoring date</label>
<input name='monitoring_date' type='date'></div>
<div><label>نتيجة المتابعة Monitoring findings</label><input name='monitoring_findings'></div>
<div><label>حالة الحل Resolution state</label>
<select name='resolution_state'>
<option value=''>اختر — choose</option>
<option value='implemented'>اتنفذ — implemented</option>
<option value='not_yet'>لسه ما اتنفذش — not yet implemented</option></select></div>
<div><label>تاريخ الحل Resolution date</label>
<input name='resolution_date' type='date'></div>
<div><label>إجراء الحل Resolution measure</label><input name='resolution_measure'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المتابعة والحل — Correct monitoring and resolution</button></form>
<form method='post' action='/road-safety/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_road_safety(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_road_safety(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/road-safety")
        self.store.audit(contract_id, "road_safety", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/road-safety")

    def road_safety_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_road_safety(entry_id)
        if not row:
            return error_page(["road safety entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_road_safety(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_road_safety_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown road safety action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/road-safety")
        self.store.audit(row["contract_id"], f"road_safety_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/road-safety")
