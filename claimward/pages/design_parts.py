"""Contractor design parts register page (SPD GCC 15.1-15.2)."""

from __future__ import annotations

from typing import Any

from ..store_design_parts import CONSIDERATIONS, DESIGN_BASES, design_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "part",
    "specification_reference",
    "drawings_reference",
    "design_basis",
    "climate_stated",
    "climate_clause",
    "access_stated",
    "access_clause",
    "hazards_stated",
    "hazards_clause",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _consideration_inputs(prefix: str = "") -> str:
    blocks = []
    for key, label in CONSIDERATIONS.items():
        blocks.append(
            f"<div><label>{esc(label)} — stated in Specification? *</label>"
            f"<select name='{prefix}{key}_stated'>"
            "<option value=''>اختر — choose</option>"
            "<option value='yes'>مذكور — stated</option>"
            "<option value='no'>مش مذكور — not stated</option></select></div>"
            f"<div><label>بند المواصفات Specification clause</label>"
            f"<input name='{prefix}{key}_clause'></div>"
        )
    return "".join(blocks)


class DesignPartsMixin(PageHost):
    def design_parts_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_design_parts(contract_id)
        totals = self.store.design_part_totals(contract_id)
        blocks = [self._design_block(row) for row in rows]
        body = f"""
<h1>أجزاء تصميم المقاول — Contractor design parts</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول بينفذ ويركب الأعمال حسب المواصفات والرسومات
(GCC 15.1). ولو العقد بيحدد إن المقاول يصمم جزء من الأعمال
الدائمة، يراعي متطلبات صاحب العمل اللي ممكن تشمل، لو مذكورة
في المواصفات: (أ) تصميم العناصر الإنشائية مع مراعاة تغير
المناخ، (ب) الوصول الشامل universal access، (ج) مخاطر تعرض
الجمهور للحوادث التشغيلية أو المخاطر الطبيعية ومنها الطقس
المتطرف (GCC 15.2). كل اعتبار بيتختار صراحة مذكور ولا لأ،
والمذكور لازم يتسمّى بنده في المواصفات، ومفيش اعتبار
بيتخترع.
المصدر: World Bank SPD Small Works GCC 15.1-15.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall construct and install the Works in
accordance with the Specification and Drawings. If the Contract
specifies that the Contractor shall design any part of the
permanent Works, the Contractor shall take into account the
Employer's requirements which may include, if stated in the
Specification, climate change, universal access and incremental
public-exposure risks.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>أجزاء تصميم Design parts</th>
<th>تنفيذ بس Construct-only</th><th>مناخ Climate</th>
<th>وصول شامل Access</th><th>مخاطر Hazards</th>
<th>باعتبارات With considerations</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["design_parts"]}</td>
<td class='num'>{totals["construct_only"]}</td>
<td class='num'>{totals["climate"]}</td>
<td class='num'>{totals["access"]}</td>
<td class='num'>{totals["hazards"]}</td>
<td class='num'>{totals["with_considerations"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش أجزاء — no design parts yet.</p>"}
<div class='card'><h2>جزء جديد — New design part</h2>
<form method='post' action='/contracts/{contract_id}/design-parts'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>الجزء Part *</label><input name='part' required></div>
<div><label>مرجع المواصفات Specification reference *</label>
<input name='specification_reference' required></div>
<div><label>مرجع الرسومات Drawings reference *</label>
<input name='drawings_reference' required></div>
<div><label>الأساس Design basis *</label>
<select name='design_basis' required>
<option value=''>اختر — choose</option>{_options(DESIGN_BASES)}
</select></div>
{_consideration_inputs()}
</div>
<button>سجل الجزء — Record design part</button></form></div>"""
        return page("أجزاء تصميم المقاول", body)

    def _design_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>جزء Part {esc(row["reference"])} — {esc(row["part"])}</h2>
<p>{esc(row["specification_reference"])} | {esc(row["drawings_reference"])}<br>
الأساس Basis: {esc(DESIGN_BASES[row["design_basis"]])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(design_standing(row))}</strong></p>
<form method='post' action='/design-parts/{row["id"]}/correct'>
<div class='grid'>
{_consideration_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الاعتبارات — Correct considerations</button></form>
<form method='post' action='/design-parts/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_design_part(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_design_part(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/design-parts")
        self.store.audit(contract_id, "design_part", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/design-parts")

    def design_part_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_design_part(entry_id)
        if not row:
            return error_page(["design part entry not found"], status=404)
        try:
            if action == "correct":
                fields = {
                    k: _first(form, k)
                    for k in (
                        "climate_stated",
                        "climate_clause",
                        "access_stated",
                        "access_clause",
                        "hazards_stated",
                        "hazards_clause",
                        "reason",
                    )
                }
                self.store.correct_design_part(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_design_part_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown design part action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/design-parts")
        self.store.audit(row["contract_id"], f"design_part_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/design-parts")
