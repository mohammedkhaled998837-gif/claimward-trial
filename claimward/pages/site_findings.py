"""Archaeological and geological findings register page (SPD GCC 19.1)."""

from __future__ import annotations

from typing import Any

from ..store_site_findings import ENTRY_FIELDS, KINDS, site_finding_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_ACTIONS = {
    "notify": ("notification", ("notification_date",)),
    "instruct": ("instruction", ("instruction_date", "instruction_reference")),
    "custody": ("custody", ("custody_date", "custody_reference")),
    "withdraw-notification": ("notification", ()),
    "withdraw-instruction": ("instruction", ()),
    "withdraw-custody": ("custody", ()),
}


class SiteFindingsMixin(PageHost):
    def site_findings_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "site-findings", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_site_findings(contract_id)
        totals = self.store.site_finding_totals(contract_id)
        if as_of is None:
            as_of_note = (
                "<p>اختار تاريخ عرض as_of عشان أيام انتظار إخطار مدير "
                "المشروع تتحسب؛ من غيره الاكتشاف المستني بيظهر awaiting "
                "PM notification من غير عدد أيام. (Choose an as_of date "
                "to count notification waiting days; without one, awaiting "
                "is named with no day count.)</p>"
            )
        else:
            as_of_note = (
                f"<p>أيام الانتظار محسوبة عند {as_of.isoformat()} — waiting days counted at {as_of.isoformat()}.</p>"
            )
        blocks = []
        for row in rows:
            standing = site_finding_standing(row, as_of)
            fenced_text = (
                "المنطقة مسوّرة — area fenced off" if row["fenced"] == "yes" else "المنطقة مش مسوّرة — not fenced"
            )
            facts = []
            forms = []
            if row["notification_date"]:
                facts.append(f"أُخطر مدير المشروع PM notified: {esc(row['notification_date'])}")
                forms.append(
                    self._withdraw_form(row, "withdraw-notification", "اسحب الإخطار بسبب — Withdraw notification")
                )
            else:
                facts.append("لسه ما أُخطرش مدير المشروع — PM not notified yet")
                forms.append(
                    f"""
<form method='post' action='/site-findings/{row["id"]}/notify'>
<label>تاريخ إخطار مدير المشروع Notification date *</label>
<input name='notification_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required>
<button class='secondary'>سجل الإخطار — Record notification</button></form>"""
                )
            if row["instruction_date"]:
                facts.append(
                    f"تعليمات مدير المشروع PM instruction: {esc(row['instruction_date'])} "
                    f"بمرجع by {esc(row['instruction_reference'])}"
                )
                forms.append(
                    self._withdraw_form(row, "withdraw-instruction", "اسحب التعليمات بسبب — Withdraw instruction")
                )
            else:
                facts.append("لسه مفيش تعليمات من مدير المشروع — no PM instruction yet")
                forms.append(
                    f"""
<form method='post' action='/site-findings/{row["id"]}/instruct'>
<div class='grid'>
<div><label>تاريخ تعليمات مدير المشروع Instruction date *</label>
<input name='instruction_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>مرجع التعليمات Instruction reference *</label>
<input name='instruction_reference' required></div>
</div>
<button class='secondary'>سجل التعليمات — Record instruction</button></form>"""
                )
            if row["custody_date"]:
                facts.append(
                    f"في عهدة المالك Employer custody: {esc(row['custody_date'])} "
                    f"بمرجع by {esc(row['custody_reference'])}"
                )
                forms.append(self._withdraw_form(row, "withdraw-custody", "اسحب العهدة بسبب — Withdraw custody"))
            else:
                facts.append("لسه مش في عهدة المالك — not in Employer custody yet")
                forms.append(
                    f"""
<form method='post' action='/site-findings/{row["id"]}/custody'>
<div class='grid'>
<div><label>تاريخ عهدة المالك Custody date *</label>
<input name='custody_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>مرجع التسليم Custody reference *</label>
<input name='custody_reference' required></div>
</div>
<button class='secondary'>سجل العهدة — Record custody</button></form>"""
                )
            action_name = "cancel" if row["status"] == "standing" else "restore"
            action_label = (
                "الغِ الاكتشاف بسبب — Cancel finding"
                if action_name == "cancel"
                else "استرجع الاكتشاف بسبب — Restore finding"
            )
            blocks.append(f"""
<div class='card'><h2>اكتشاف Finding {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["kind"]])} |
تاريخ الاكتشاف Discovered: {esc(row["discovery_date"])} |
{fenced_text} |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
{esc(row["description"])}<br>
{"<br>".join(facts)}<br>
الوضع Standing: <strong>{esc(standing)}</strong></p>
{"".join(forms)}
<form method='post' action='/site-findings/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>""")
        body = f"""
<h1>الاكتشافات الأثرية والجيولوجية — Archaeological &amp; geological findings</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>الحفريات والعملات والآثار والمنشآت وأي بقايا أو عناصر ذات
أهمية جيولوجية أو أثرية أو تاريخية أو معمارية أو دينية تتلاقى في
الموقع بتتحط في رعاية وعهدة المالك؛ المقاول ياخد احتياطات معقولة
ومنها تسوير المنطقة، ويخطر مدير المشروع بأسرع ما يمكن بعد
الاكتشاف، وينفذ تعليماته (GCC 19.1). سجّل كل اكتشاف هنا بنوعه
المختار صراحة وهل المنطقة مسوّرة، وبعدين الإخطار والتعليمات
والعهدة لما يحصلوا؛ اللي لسه ما أُخطرش بيظهر awaiting PM
notification وأيام انتظاره بتتحسب عند تاريخ عرض تختاره بس.
المصدر: World Bank SPD Small Works GCC 19.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Findings are placed under the Employer's care and custody; the
Contractor fences off the area, notifies the Project Manager as
soon as practicable, and carries out the PM's instructions.)</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/site-findings'>
<label>تاريخ العرض As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>اعرض عند التاريخ — Show at date</button></form>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>مستنية إخطار Awaiting notification</th>
<th>مستنية تعليمات Awaiting instruction</th><th>مستنية عهدة Awaiting custody</th>
<th>في عهدة المالك In custody</th><th>مش مسوّرة Not fenced</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["awaiting_notification"]}</td>
<td class='num'>{totals["awaiting_instruction"]}</td>
<td class='num'>{totals["awaiting_custody"]}</td>
<td class='num'>{totals["in_custody"]}</td>
<td class='num'>{totals["not_fenced"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش اكتشافات — no site findings yet.</p>"}
<div class='card'><h2>اكتشاف جديد — New finding</h2>
<form method='post' action='/contracts/{contract_id}/site-findings'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>تاريخ الاكتشاف Discovery date *</label>
<input name='discovery_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>
<option value='fossil'>حفرية — fossil</option>
<option value='coin_or_antiquity'>عملة أو أثر — coin / antiquity</option>
<option value='structure'>منشأ — structure</option>
<option value='other_interest'>بقايا أخرى ذات أهمية — other interest</option>
</select></div>
<div><label>المنطقة مسوّرة؟ Area fenced off? *</label>
<select name='fenced' required>
<option value=''>اختر — choose</option>
<option value='yes'>أيوه مسوّرة — yes, fenced</option>
<option value='no'>لأ مش مسوّرة — no, not fenced</option>
</select></div>
</div>
<label>الوصف والمكان Description &amp; location *</label>
<textarea name='description' rows='3' required></textarea>
<button>سجل الاكتشاف — Record finding</button></form></div>"""
        return page("الاكتشافات الأثرية والجيولوجية", body)

    @staticmethod
    def _withdraw_form(row: dict[str, Any], action: str, label: str) -> str:
        return f"""
<form method='post' action='/site-findings/{row["id"]}/{action}'>
<input name='reason' placeholder='سبب السحب Reason' required>
<button class='secondary'>{label}</button></form>"""

    def create_site_finding(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_site_finding(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/site-findings")
        self.store.audit(contract_id, "site_finding", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/site-findings")

    def site_finding_action(self, finding_id: int, form: Form, action: str) -> Response:
        row = self.store.get_site_finding(finding_id)
        if not row:
            return error_page(["site finding not found"], status=404)
        try:
            if action in _ACTIONS:
                fact, keys = _ACTIONS[action]
                if keys:
                    fields = {k: _first(form, k) for k in keys}
                    self.store.record_site_finding_fact(finding_id, fact, fields)
                else:
                    self.store.withdraw_site_finding_fact(finding_id, fact, _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_site_finding_status(finding_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown site finding action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/site-findings")
        self.store.audit(row["contract_id"], f"site_finding_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/site-findings")
