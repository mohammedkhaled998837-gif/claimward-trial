"""Site property register page (SPD GCC 63.1)."""

from __future__ import annotations

from typing import Any

from ..store_site_property import ENTRY_FIELDS, OUTCOMES, PROPERTY_KINDS, property_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _outcome_inputs() -> str:
    return f"""
<div><label>نتيجة الإنهاء Termination outcome *</label>
<select name='outcome' required>
<option value=''>اختر — choose</option>{_options(OUTCOMES)}
</select></div>
<div><label>مرجع الإنهاء Termination reference</label>
<input name='termination_reference'></div>"""


class SitePropertyMixin(PageHost):
    def site_property_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_site_property(contract_id)
        totals = self.store.site_property_totals(contract_id)
        blocks = [self._property_block(row) for row in rows]
        body = f"""
<h1>ملكية الموقع عند الإنهاء — Site property</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>كل الخامات في الموقع والمعدات الرئيسية والمعدات والأعمال
المؤقتة والأعمال بتعتبر ملك صاحب العمل لو العقد اتنهى بسبب
إخلال المقاول (GCC 63.1). النتيجة بتتختار صراحة، والإنهاء
لسبب تاني مش بيخلي الحاجة ملك صاحب العمل بالبند ده، ومفيش
ملكية تانية بتتخترع.
المصدر: World Bank SPD Small Works GCC 63.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(All Materials on the Site, Plant, Equipment, Temporary Works,
and Works shall be deemed to be the property of the Employer if
the Contract is terminated because of the Contractor's
default.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>خامات Materials</th>
<th>معدات رئيسية Plant</th><th>معدات Equipment</th>
<th>أعمال مؤقتة Temporary works</th><th>أعمال Works</th>
<th>ملك صاحب العمل Deemed Employer's</th>
<th>إنهاء تاني Other termination</th><th>مستنية Awaiting</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["materials"]}</td>
<td class='num'>{totals["plant"]}</td>
<td class='num'>{totals["equipment"]}</td>
<td class='num'>{totals["temporary_works"]}</td>
<td class='num'>{totals["works"]}</td>
<td class='num'>{totals["deemed_employer"]}</td>
<td class='num'>{totals["other_termination"]}</td>
<td class='num'>{totals["awaiting"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات — no site property yet.</p>"}
<div class='card'><h2>سجل جديد — New site property</h2>
<form method='post' action='/contracts/{contract_id}/site-property'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>الحاجة Item *</label><input name='item' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>{_options(PROPERTY_KINDS)}
</select></div>
<div><label>الكمية Quantity *</label><input name='quantity' required></div>
<div><label>الوحدة Unit *</label><input name='unit' required></div>
<div><label>المكان في الموقع Place on Site *</label>
<input name='place' required></div>
{_outcome_inputs()}
</div>
<button>سجل — Record site property</button></form></div>"""
        return page("ملكية الموقع عند الإنهاء", body)

    def _property_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["item"])}</h2>
<p>{esc(PROPERTY_KINDS[row["kind"]])} | {esc(row["quantity"])}
{esc(row["unit"])} | {esc(row["place"])}<br>
النتيجة Outcome: {esc(OUTCOMES[row["outcome"]])}
{esc(row["termination_reference"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(property_standing(row))}</strong></p>
<form method='post' action='/site-property/{row["id"]}/correct'>
<div class='grid'>
{_outcome_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح النتيجة — Correct outcome</button></form>
<form method='post' action='/site-property/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_site_property(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_site_property(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/site-property")
        self.store.audit(contract_id, "site_property", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/site-property")

    def site_property_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_site_property(entry_id)
        if not row:
            return error_page(["site property entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("outcome", "termination_reference", "reason")}
                self.store.correct_site_property(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_site_property_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown site property action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/site-property")
        self.store.audit(row["contract_id"], f"site_property_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/site-property")
