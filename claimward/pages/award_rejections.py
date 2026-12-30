"""Award rejection page (SPD Appendix A 2.2(b))."""

from __future__ import annotations

from typing import Any

from ..store_award_rejections import award_rejections_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import practice_select

_METRIC_FIELDS = (
    "recommended_party",
    "determination_date",
    "practice",
    "actor_kind",
    "engagement",
    "outcome",
    "rejection_details",
    "not_rejected_basis",
)
_FIELDS = ("reference", *_METRIC_FIELDS)


def _metric_inputs() -> str:
    return (
        """
<div><label>الطرف الموصى بالترسية Recommended party *</label>
<input name='recommended_party' required></div>
<div><label>تاريخ القرار Determination date *</label>
<input name='determination_date' required></div>
"""
        + practice_select()
        + "\n"
        + """<div><label>الفاعل Actor *</label>
<select name='actor_kind' required>
<option value=''>اختر — choose</option>
<option value='firm'>الشركة/الفرد — firm or individual</option>
<option value='personnel'>موظفون — personnel</option>
<option value='agent'>وكيل — agent</option>
<option value='sub_consultant'>استشاري باطن — sub-consultant</option>
<option value='sub_contractor'>مقاول باطن — sub-contractor</option>
<option value='service_provider'>مقدم خدمة — service provider</option>
<option value='supplier'>مورد — supplier</option>
<option value='employee'>موظف عندهم — their employee</option>
</select></div>
<div><label>المشاركة Engagement *</label>
<select name='engagement' required>
<option value=''>اختر — choose</option>
<option value='direct'>مباشرة — direct</option>
<option value='indirect'>غير مباشرة — indirect</option>
</select></div>
<div><label>النتيجة Outcome *</label>
<select name='outcome' required>
<option value=''>اختر — choose</option>
<option value='rejected'>اترفضت الترسية — proposal rejected</option>
<option value='not_rejected'>ما اترفضتش — not rejected</option>
</select></div>
<div><label>تفاصيل الرفض Rejection details</label>
<input name='rejection_details'></div>
<div><label>أساس عدم الرفض Basis if not rejected</label>
<input name='not_rejected_basis'></div>"""
    )


class AwardRejectionsMixin(PageHost):
    def award_rejections_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_award_rejections(contract_id)
        totals = self.store.award_rejections_totals(contract_id)
        blocks = [self._award_rejections_block(row) for row in rows]
        body = f"""
<h1>رفض الترسية — Award rejections</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>البنك بيرفض مقترح الترسية لو قرر إن الشركة أو الفرد
الموصى بالترسية عليه، أو أي حد من موظفينه أو وكلائه أو
استشاريي/مقاولي الباطن أو مقدمي الخدمة أو الموردين أو
موظفينهم، شارك مباشرة أو غير مباشرة في ممارسات فساد أو
احتيال أو تواطؤ أو إكراه أو عرقلة في المنافسة على العقد
(Appendix A 2.2(b)). كل سجل قرار واحد: المرجع والطرف
الموصى به وتاريخ القرار بيتكتبوا زي ما هما. الممارسة
والفاعل والمشاركة صريحين من غير افتراضي. النتيجة صريحة:
اترفضت بتفاصيل الرفض زي ما اتكتبت ومن غير أساس، أو ما
اترفضتش بالأساس زي ما اتكتب ومن غير تفاصيل وبيتمسّى كده
ضد البند.
المصدر: World Bank SPD Small Works Appendix A 2.2(b)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Bank rejects a proposal for award if it determines
the recommended firm or individual, its personnel, agents,
sub-consultants, sub-contractors, service providers,
suppliers and/or their employees engaged directly or
indirectly in corrupt, fraudulent, collusive, coercive or
obstructive practices in competing for the contract,
Appendix A 2.2(b).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th>
<th>اترفضت Rejected</th>
<th>ما اترفضتش Not rejected</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["rejected"]}</td>
<td class='num'>{totals["not_rejected"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات رفض ترسية — no award rejection records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/award-rejections'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
{_metric_inputs()}
</div>
<button>سجل — Record award rejection</button></form></div>"""
        return page("رفض الترسية", body)

    def _award_rejections_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["determination_date"])}</h2>
<p>الطرف Recommended party: {esc(row["recommended_party"])}،
الممارسة Practice: {esc(row["practice"])}، الفاعل Actor:
{esc(row["actor_kind"])}، المشاركة Engagement:
{esc(row["engagement"])}، النتيجة Outcome:
{esc(row["outcome"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(award_rejections_standing(row))}</strong></p>
<form method='post' action='/award-rejections/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct record</button></form>
<form method='post' action='/award-rejections/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_award_rejections(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_award_rejections(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/award-rejections")
        self.store.audit(contract_id, "award_rejections", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/award-rejections")

    def award_rejections_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_award_rejections(entry_id)
        if not row:
            return error_page(["award rejection entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_award_rejections(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_award_rejections_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown award rejection action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/award-rejections")
        self.store.audit(row["contract_id"], f"award_rejections_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/award-rejections")
