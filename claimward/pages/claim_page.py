"""The claim page itself, composed from computation,
rendering-block and action-form mixins."""

from __future__ import annotations

from decimal import Decimal
from typing import cast

from ..domain import stale_price_index_errors
from ..money import fmt, fmt_plain, fmt_qty
from .claim_blocks import ClaimBlocksMixin
from .claim_compute import ClaimComputeMixin
from .claim_page_forms import ClaimPageFormsMixin
from .common import (
    Query,
    Response,
    Row,
    _claim_kind_suffix,
    _price_audit_block,
    _settings_lines,
    error_page,
    esc,
    legacy_mismatch_warning,
    page,
    redirect,
)


class ClaimPageMixin(ClaimComputeMixin, ClaimBlocksMixin, ClaimPageFormsMixin):
    def claim_page(self, claim_id: int, query: Query, printable: bool = False, view: str | None = None) -> Response:
        claim = self.store.get_claim(claim_id)
        if not claim:
            return error_page(["المستخلص غير موجود"], status=404)
        contract = self.store.get_contract(claim["contract_id"])
        certified_snapshot = self._snapshot(claim, "certified")
        claimed_snapshot = self._snapshot(claim, "claimed")
        if view == "claimed" and not claimed_snapshot:
            return error_page(
                ["المستخلص لسه ما اتقدّمش — no claimed version exists until the claim is submitted"],
                f"/claims/{claim_id}",
            )
        if view == "certified" and not certified_snapshot:
            return error_page(
                ["المستخلص لسه ما اعتمدش — no certified version exists until the claim is certified"],
                f"/claims/{claim_id}",
            )
        if view == "claimed":
            result, position = cast(Row, claimed_snapshot), "المطلوب — CLAIMED (مجمّد)"
        elif view == "certified" or certified_snapshot:
            result, position = cast(Row, certified_snapshot), "المعتمد — CERTIFIED"
        elif claimed_snapshot:
            result, position = claimed_snapshot, "المطلوب — CLAIMED (مجمّد)"
        else:
            _, result = self.compute_for_claim(claim)
            position = "مسودة — DRAFT"
        meta = result.get("meta", {})
        display_contract = meta.get("contract_snapshot") or contract
        frozen_view = bool(view or printable or claim["status"] in ("certified", "superseded", "returned"))
        if frozen_view and "deductions" in meta:
            deductions = meta["deductions"]
            sheets = meta.get("measurement_sheets", [])
            withholdings = meta.get("withholdings", [])
        else:
            deductions = self.store.list_deductions(claim_id)
            sheets = self.store.list_measurement_sheets(claim_id)
            withholdings = self._claim_withholdings(claim) + [
                w
                for w in self.store.list_withholdings(claim["contract_id"])
                if w["status"] == "held" and w["claim_number"] < claim["number"]
            ]
        items = self.store.list_items(claim["contract_id"])
        legacy_warning = ""
        if claim["status"] == "draft" and not view and not printable:
            _, per_item = self.store.previous_position(claim["contract_id"], before_number=claim["number"])
            legacy_warning = legacy_mismatch_warning(per_item)

        notice = ""
        if query.get("saved"):
            notice = "<div class='ok'>اتحفظ — saved.</div>"
        elif query.get("imported"):
            notice = f"<div class='ok'>تم استيراد {esc(query['imported'])} سطر حصر — measurement rows imported.</div>"

        deduction_rows = "".join(
            f"<tr><td>{esc(d['item_code'] or '—')}</td>"
            f"<td class='num'>{fmt_qty(d['qty_deducted'])}</td>"
            f"<td class='num'>{fmt(d['amount_deducted'])}</td>"
            f"<td>{esc(d['reason'])}</td>"
            + (
                f"<td class='noprint'><form method='post' "
                f"action='/claims/{claim_id}/deductions/{d['id']}/delete'>"
                f"<button class='secondary' type='submit'>"
                f"حذف/تصحيح الخصم</button></form></td>"
                if claim["status"] == "submitted" and not frozen_view and d.get("id")
                else "<td></td>"
            )
            + "</tr>"
            for d in deductions
        )
        deductions_block = (
            "<table><tr><th>البند</th><th>كمية مخصومة</th><th>مبلغ مخصوم</th>"
            f"<th>السبب Reason</th></tr>{deduction_rows}</table>"
            if deductions
            else "<p>مفيش خصومات مسجلة.</p>"
        )

        sheet_rows = "".join(
            f"<tr><td>{esc(s['item_code'])}</td><td>{esc(s['location'])}</td>"
            f"<td>{esc(s['dimensions'])}</td><td>{esc(s['count'])}</td>"
            f"<td class='num'>{fmt_qty(s['quantity'])}</td>"
            f"<td>{esc(s['item_unit'])}</td><td>{esc(s['measured_on'])}</td>"
            f"<td>{esc(s['measured_by'])}</td>"
            f"<td>{esc(s.get('notes') or '')}</td>"
            + (
                f"<td class='noprint'><form method='post' "
                f"action='/claims/{claim_id}/measurement-sheets/{s['id']}/delete'>"
                f"<button class='secondary' type='submit'>حذف الكشف</button>"
                f"</form></td>"
                if claim["status"] not in ("certified", "superseded") and not frozen_view and s.get("id")
                else "<td></td>"
            )
            + "</tr>"
            for s in sheets
        )
        sheets_block = (
            "<table><tr><th>البند</th><th>المكان/المحور</th><th>الأبعاد</th>"
            "<th>العدد</th><th>الكمية</th><th>الوحدة</th><th>التاريخ</th>"
            f"<th>الحاصر</th><th>ملاحظات Notes</th></tr>{sheet_rows}</table>"
            if sheets
            else "<p>مفيش كشوف حصر مرفقة بالمستخلص ده.</p>"
        )

        claimed_block = ""
        if certified_snapshot and claimed_snapshot:
            claimed_block = f"""
<h2>المطلوب مقابل المعتمد — Claimed vs certified</h2>
<p>إجمالي مطلوب هذا المستخلص:
<span class='num'>{fmt(claimed_snapshot["summary"]["gross_current"])}</span> |
إجمالي معتمد هذا المستخلص:
<span class='num'>{fmt(certified_snapshot["summary"]["gross_current"])}</span> |
الفرق:
<span class='num'>{fmt(certified_snapshot["summary"]["gross_current"] - claimed_snapshot["summary"]["gross_current"])}</span><br>
إجمالي المطلوب تراكميًا:
<span class='num'>{fmt(claimed_snapshot["summary"]["gross_cum"])}</span> |
إجمالي المعتمد تراكميًا:
<span class='num'>{fmt(certified_snapshot["summary"]["gross_cum"])}</span>
{esc(contract["currency"])}. المستخلص الجاي هيبدأ من المعتمد.
النسخة المطلوبة كما قُدّمت محفوظة ومسترجعة:
<a href='/claims/{claim_id}/claimed'>المطلوب — claimed pack</a> |
<a href='/claims/{claim_id}/claimed.csv'>claimed CSV</a> |
<a href='/claims/{claim_id}/certified'>المعتمد — certified pack</a> |
<a href='/claims/{claim_id}/certified.csv'>certified CSV</a></p>"""

        actions = ""
        if not printable:
            actions = self._claim_actions(claim, contract, items)

        body = f"""
<p class='noprint'><a href='/contracts/{contract["id"]}'>
← {esc(contract["name"])}</a> |
<a href='/claims/{claim_id}/print'>نسخة الطباعة — Print</a> |
<a href='/claims/{claim_id}/export.csv'>تصدير CSV — Export CSV</a>
{f"| <a href='/claims/{claim_id}/claimed'>النسخة المطلوبة — Claimed</a> | <a href='/claims/{claim_id}/claimed.csv'>claimed CSV</a>" if claimed_snapshot else ""}
{f"| <a href='/claims/{claim_id}/certified'>النسخة المعتمدة — Certified</a> | <a href='/claims/{claim_id}/certified.csv'>certified CSV</a>" if certified_snapshot else ""}
</p>
<h1>مستخلص رقم {claim["number"]}{_claim_kind_suffix(claim["is_final"])[0]}
{f" — نسخة مصححة {claim['version']} (الأصل محفوظ)" if claim.get("version", 1) > 1 else ""}
{" — نسخة مستبدَلة بنسخة مصححة" if claim["status"] == "superseded" else ""}
— Payment claim {claim["number"]}{_claim_kind_suffix(claim["is_final"])[1]}</h1>
{notice}
{legacy_warning}
<div class='card'>
<p>العقد: {esc(display_contract["name"])}
{f"رقم {esc(display_contract['contract_number'])}" if display_contract.get("contract_number") else ""}
| المشروع: {esc(display_contract["project"])} |
المالك: {esc(display_contract["owner"])} |
الاستشاري: {esc(meta.get("consultant_name") or claim.get("consultant_name") or display_contract["consultant"])} |
أعدّه مهندس المكتب الفني: {esc(meta.get("prepared_by") or claim.get("prepared_by") or "—")}<br>
المقاول: {esc(display_contract.get("contractor") or "—")}
{esc(display_contract.get("contractor_address") or "")}
{f"| المستفيد: {esc(display_contract['payee'])}" if display_contract.get("payee") else ""}
{f"| للاستفسار: {esc(display_contract['contact'])}" if display_contract.get("contact") else ""}<br>
الفترة: {esc(claim["period_from"])} ← {esc(claim["period_to"])}
{f"| تاريخ التقديم المسجل: {esc(claim['submitted_date'])}" if claim.get("submitted_date") else ""}
{f"| تاريخ الشهادة المسجل: {esc(claim['certificate_date'])}" if claim.get("certificate_date") else ""} |
{f"<br><strong>مرتجع للتصحيح — returned {esc(claim['returned_date'])}: {esc(claim['return_reason'])}</strong> النسخة دي محفوظة زي ما اتقدّمت؛ التصليح في نسخة معادة. This returned version is preserved as submitted; rework it as a new version.<br>" if claim["status"] == "returned" else ""}
{f"سبب تصحيح الكمية: {esc(meta.get('correction_reason') or claim.get('correction_reason'))}<br>" if (meta.get("correction_reason") or claim.get("correction_reason")) else ""}
البلد — Country: {esc(display_contract.get("country") or meta.get("country") or "مش مسجل")} |
العملة: {esc(display_contract["currency"])} | الحالة: {esc(position)} |
إصدار المستند: نسخة {claim.get("version", 1)}<br>
نظام العقد: {esc(contract["rule_set"])}<br>
إعدادات مستخدمة فعلًا:<br>
{_settings_lines(display_contract, Decimal(meta.get("revised_contract_value") or display_contract["contract_amount"]))}<br>
قيمة العقد الأصلية: <span class='num'>{fmt(display_contract["contract_amount"])}</span> |
أوامر تغيير معتمدة: <span class='num'>{fmt(Decimal(meta.get("revised_contract_value") or display_contract["contract_amount"]) - Decimal(display_contract["contract_amount"]))}</span> |
القيمة بعد أوامر التغيير:
<span class='num'>{fmt(meta.get("revised_contract_value") or display_contract["contract_amount"])}</span>
{esc(display_contract["currency"])}
{f"<br>تاريخ الإتمام التعاقدي: {esc(display_contract['completion_date'])} | تاريخ شهادة الإتمام: {esc(claim['completion_certificate_date'])} | أيام التأخير: {fmt_plain(result['summary']['delay_days_cumulative'])} يوم" if claim.get("completion_certificate_date") else ""}
<br>أيام التأخير التراكمية: السابق المعتمد {fmt_plain(meta.get("delay_days_previous_cumulative") or self._previous_delay(claim["contract_id"], before_number=claim["number"], supersedes_id=claim.get("supersedes_id"))[0])} يوم ← هذا المستخلص {fmt_plain(result["summary"]["delay_days_cumulative"])} يوم — previous certified cumulative delay days to this claim
{f"<br>سبب تصحيح أيام التأخير: {esc(claim['delay_days_reason'])}" if claim.get("delay_days_reason") else ""}
</p>
{self._payment_due(display_contract, claim)}
</div>
<h2>بنود الأعمال — سابق / حالي / تراكمي</h2>
{self._lines_table(result, display_contract, claim)}
{self._book_claim_notes(claim["contract_id"], claimed_snapshot) if not printable else ""}
<h2>ملخص المستخلص — Claim summary</h2>
{self._summary_rows(display_contract, result["summary"], result, claim)}
{("<div class='warn'>" + "<br>".join(esc(e) for e in stale_price_index_errors(display_contract, claim["period_from"], claim["period_to"])) + "</div>") if claim["status"] == "draft" and not view and stale_price_index_errors(display_contract, claim["period_from"], claim["period_to"]) else ""}
{_price_audit_block(display_contract, result["summary"])}
{self._statements_block(display_contract, claim, result)}
{claimed_block}
{self._variation_summary(display_contract, result)}
{self._final_closing_block(display_contract, claim, result)}
<h2>خصومات الاستشاري — Consultant deductions</h2>
{deductions_block}
<h2>مبالغ محجوزة لالتزامات غير منفذة — Withholding (GCC 44.7–44.9)</h2>
{self._withholdings_block(claim, withholdings, frozen_view)}
<h2>كشوف الحصر — Measurement sheets</h2>
{sheets_block}
<div class='card'><h2>المرفقات والتوقيعات — Attachments and signatures</h2>
<p>المرفقات: كشوف الحصر أعلاه ({len(sheets)})، أوامر التغيير المعتمدة،
خصومات الاستشاري المسجلة ({len(deductions)})،
مبالغ محجوزة ({len(withholdings)}).</p>
<table><tr><th>مهندس المكتب الفني (المقاول) — يوقّع على المطلوب</th>
<th>استشاري المالك — يوقّع على المعتمد</th>
<th>المالك</th></tr>
<tr><td style='height:3.2rem'>{esc(meta.get("prepared_by") or claim.get("prepared_by") or "الاسم")} — التوقيع والتاريخ</td>
<td>{esc(meta.get("consultant_name") or claim.get("consultant_name") or "الاسم")} — التوقيع والتاريخ</td>
<td>الاسم والتوقيع والتاريخ</td></tr></table>
<p><small>الحالة الموقّع عليها في هذه النسخة: {esc(position)} |
إصدار المستند: نسخة {claim.get("version", 1)}</small></p>
</div>
{actions}"""
        return page(f"مستخلص {claim['number']}", body)

    def unsubmit_claim(self, claim_id: int) -> Response:
        claim = self.store.get_claim(claim_id)
        if not claim or claim["status"] != "submitted":
            return error_page(["سحب التقديم لمستخلص مقدّم بس"], f"/claims/{claim_id}")
        self.store.return_claim_to_draft(claim_id)
        self.store.audit(claim["contract_id"], "claim_unsubmitted", f"claim {claim['number']}")
        return redirect(f"/claims/{claim_id}?saved=1")

    def delete_contract(self, contract_id: int) -> Response:
        try:
            deleted = self.store.delete_contract(contract_id)
        except ValueError as exc:
            return error_page([str(exc)], "/", status=404)
        if not deleted:
            return error_page(
                [
                    "العقد عليه مستخلصات — contract has claims; correct or "
                    "supersede them instead of deleting the contract"
                ],
                f"/contracts/{contract_id}",
            )
        return redirect("/")
