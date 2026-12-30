"""Workers' organizations register page (SPD GCC 9.4.17)."""

from __future__ import annotations

from typing import Any

from ..store_workers_organizations import ENTRY_FIELDS, LAW_STATES, workers_organizations_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import incident_inputs

_FIELDS = ENTRY_FIELDS
_ARRANGEMENT_FIELDS = ("arrangement_state", "arrangement_date", "arrangement_detail", "not_influenced")


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _arrangement_inputs() -> str:
    return """
<div><label>حالة الترتيب Arrangement state *</label>
<select name='arrangement_state' required>
<option value=''>اختر — choose</option>
<option value='provided'>اتوفّر — provided / enabled</option>
<option value='not_yet'>لسه ما اتوفّرش — not yet provided</option>
</select></div>
<div><label>تاريخ الترتيب Arrangement date</label>
<input name='arrangement_date' type='date'></div>
<div><label>تفاصيل الترتيب Arrangement detail</label>
<input name='arrangement_detail'></div>
<div><label>المقاول ما بيأثرش ولا يسيطر؟ Not influenced or controlled</label>
<select name='not_influenced'>
<option value=''>اختر — choose</option>
<option value='yes'>أيوه — yes</option>
<option value='no'>لأ — no</option>
</select></div>"""


class WorkersOrganizationsMixin(PageHost):
    def workers_organizations_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_workers_organizations(contract_id)
        totals = self.store.workers_organizations_totals(contract_id)
        blocks = [self._workers_organizations_block(row) for row in rows]
        body = f"""
<h1>منظمات العمال — Workers' organizations</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>حيث قوانين العمل بتعترف بحق العمال في تكوين منظمات من اختيارهم
والانضمام لها والتفاوض الجماعي من غير تدخل، المقاول يلتزم
بالقوانين دي، والمنظمات القائمة قانونًا والممثلين الشرعيين
يُحترموا ويتوفّر لهم المعلومات اللازمة لتفاوض له معنى في وقته.
وحيث القوانين بتقيّد منظمات العمال جدًا، المقاول يمكّن وسائل
بديلة للتعبير عن الشكاوى وحماية الحقوق في ظروف وشروط الشغل،
ومايسعاش للتأثير فيها أو السيطرة عليها. وممنوع التمييز أو
الانتقام ضد اللي بيشارك أو يسعى يشارك في المنظمات أو التفاوض
الجماعي أو الآليات البديلة. حالة القانون بتتختار صراحة من غير
افتراضي، والمنظمة أو الوسيلة ومجموعة العمال ومرجع قانون العمل
بيتكتبوا زي ما هم ومفيش قانون بيتخترع. حالة الترتيب صريحة
(اتوفّر بتاريخ وتفاصيل أو لسه ما اتوفّرش مسمّى ضد البند ومفيش
فترة مخترعة لكلمة «في وقته»)، وحالة حادثة التمييز أو الانتقام
صريحة (مفيش أو حصلت بتاريخ ووصف وإجراء اتاخد).
المصدر: World Bank SPD Small Works GCC 9.4.17
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Where labor laws recognize workers' rights to form and join
organizations of their choosing and bargain collectively without
interference, the Contractor complies and legally established
organizations and legitimate representatives are respected and
provided with information needed for meaningful negotiation in a
timely manner; where laws substantially restrict organizations,
alternative means are enabled without Contractor influence or
control; no discrimination or retaliation for participation,
GCC 9.4.17.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>القانون يعترف Recognizes</th>
<th>يقيّد جدًا Substantially restricts</th><th>اتوفّر Provided</th>
<th>لسه Not yet provided</th><th>مفيش حادثة No incident</th>
<th>حصلت Occurred</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["recognizes"]}</td>
<td class='num'>{totals["substantially_restricts"]}</td>
<td class='num'>{totals["provided"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["none"]}</td>
<td class='num'>{totals["occurred"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات منظمات عمال — no workers' organizations entries yet.</p>"}
<div class='card'><h2>سجل جديد — New entry</h2>
<form method='post' action='/contracts/{contract_id}/workers-organizations'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>حالة القانون Law state *</label>
<select name='law_state' required>
<option value=''>اختر — choose</option>{_options(LAW_STATES)}
</select></div>
<div><label>المنظمة أو الوسيلة Organization or means *</label>
<input name='organization_name' required></div>
<div><label>مجموعة العمال Personnel group *</label>
<input name='personnel_group' required></div>
<div><label>مرجع قانون العمل Labor-law reference *</label>
<input name='law_reference' required></div>
<div><label>تاريخ السريان Effective date *</label>
<input name='effective_date' type='date' required></div>
{_arrangement_inputs()}
{incident_inputs("حالة حادثة التمييز أو الانتقام Retaliation incident state")}
</div>
<button>سجل — Record entry</button></form></div>"""
        return page("منظمات العمال", body)

    def _workers_organizations_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["organization_name"])}</h2>
<p>{esc(row["personnel_group"])} | حالة القانون Law state: {esc(row["law_state"])}<br>
مرجع قانون العمل Labor-law reference: {esc(row["law_reference"])}<br>
من From: {esc(row["effective_date"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(workers_organizations_standing(row))}</strong></p>
<form method='post' action='/workers-organizations/{row["id"]}/correct'>
<div class='grid'>
{_arrangement_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الترتيب — Correct arrangement</button></form>
<form method='post' action='/workers-organizations/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_workers_organizations(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_workers_organizations(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/workers-organizations")
        self.store.audit(contract_id, "workers_organizations", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/workers-organizations")

    def workers_organizations_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_workers_organizations(entry_id)
        if not row:
            return error_page(["workers' organizations entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_ARRANGEMENT_FIELDS, "reason")}
                self.store.correct_workers_organizations(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_workers_organizations_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown workers' organizations action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/workers-organizations")
        self.store.audit(row["contract_id"], f"workers_organizations_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/workers-organizations")
