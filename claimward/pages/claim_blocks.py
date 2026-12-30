"""Rendered blocks of the claim page: tables and statements."""

from __future__ import annotations

from decimal import Decimal

from ..money import ZERO, fmt, fmt_plain, fmt_qty
from .claim_blocks_calc import paid_actually, printed_claim_totals, qty_deduction_value
from .claim_blocks_tables import ClaimBlocksTablesMixin
from .common import Row, esc

__all__ = ["ClaimBlocksMixin", "paid_actually", "printed_claim_totals", "qty_deduction_value"]


class ClaimBlocksMixin(ClaimBlocksTablesMixin):
    def _statements_block(self, contract: Row, claim: Row, result: Row) -> str:
        """Opening -> this claim -> closing for retention/advance/damages."""
        s = result["summary"]
        cur = esc(contract["currency"])
        held_opening = s["retention_held_cum"] - s["retention_withheld"] + s["retention_released"]
        recovered_opening = s["advance_recovered_cum"] - s["advance_recovery"]
        ld_opening = s["ld_deducted_cum"] - s["ld_this"]
        defects_days = contract.get("defects_liability_days")
        defects = contract.get("defects_liability_months")
        release_condition = ""
        if s["retention_held_cum"] > 0:
            release_condition = (
                f"<p>المحتجز الباقي {fmt(s['retention_held_cum'])} {cur} "
                f"يُصرف بعد فترة ضمان العيوب"
                f"{' (' + fmt_plain(defects_days) + ' يوم)' if defects_days is not None else ' (' + fmt_plain(defects) + ' شهر)' if defects is not None else ''}"
                " مع إصلاح كل العيوب المُبلَّغة — retention still held "
                "is released after the defects liability period with "
                "all notified defects corrected.</p>"
            )
        damages_none = (
            "<p>لا توجد غرامة تأخير هذا المستخلص — no delay damages this claim.</p>" if s["ld_this"] == 0 else ""
        )
        withholding_withheld = Decimal(s.get("withholding_withheld") or ZERO)
        withholding_released = Decimal(s.get("withholding_released") or ZERO)
        withholding_held = Decimal(s.get("withholding_held_cum") or ZERO)
        withholding_opening = withholding_held - withholding_withheld + withholding_released
        bonus_this = Decimal(s.get("bonus_this") or ZERO)
        bonus_cum = Decimal(s.get("bonus_paid_cum") or ZERO)
        bonus_opening = bonus_cum - bonus_this
        return f"""
<h2>كشوف التسوية — Statements (افتتاحي ← هذا المستخلص ← ختامي)</h2>
<h3>كشف المحتجز — Retention statement</h3>
<table><tr><th>افتتاحي Opening held</th><th>محتجز هذا المستخلص Withheld</th>
<th>مصروف هذا المستخلص Released</th><th>ختامي Closing held</th></tr>
<tr><td class='num'>{fmt(held_opening)}</td>
<td class='num'>{fmt(s["retention_withheld"])}</td>
<td class='num'>{fmt(s["retention_released"])}</td>
<td class='num'>{fmt(s["retention_held_cum"])}</td></tr></table>
{release_condition}
<h3>كشف الدفعة المقدمة — Advance statement</h3>
<table><tr><th>إجمالي الدفعة Advance paid</th>
<th>مسترد افتتاحي Opening recovered</th>
<th>مسترد هذا المستخلص Recovered</th>
<th>مسترد تراكمي Cumulative</th><th>الباقي Balance</th>
<th>مجدول لاحقًا Scheduled later</th></tr>
<tr><td class='num'>{fmt(s["advance_total"])}</td>
<td class='num'>{fmt(recovered_opening)}</td>
<td class='num'>{fmt(s["advance_recovery"])}</td>
<td class='num'>{fmt(s["advance_recovered_cum"])}</td>
<td class='num'>{fmt(s["advance_balance"])}</td>
<td class='num'>{fmt(s.get("advance_scheduled_later") or ZERO)}</td></tr></table>
<h3>كشف غرامة التأخير — Delay damages statement</h3>
<table><tr><th>مخصوم افتتاحي Opening deducted</th>
<th>هذا المستخلص This claim</th><th>تراكمي Cumulative</th>
<th>الحد الأقصى Cap</th></tr>
<tr><td class='num'>{fmt(ld_opening)}</td>
<td class='num'>{fmt(s["ld_this"])}</td>
<td class='num'>{fmt(s["ld_deducted_cum"])}</td>
<td class='num'>{fmt(s["ld_cap"]) if s["ld_cap"] is not None else "بدون حد في العقد"}</td></tr></table>
{damages_none}
<h3>كشف مكافأة الإنهاء المبكر — Early-completion bonus statement (GCC 52.1)</h3>
<p>أيام بدري {fmt_plain(s.get("early_days_cumulative") or ZERO)} − أيام تعجيل مدفوعة
{fmt_plain(s.get("acceleration_days_paid") or ZERO)} = أيام مستحقة
{fmt_plain(s.get("bonus_eligible_days") or ZERO)} × {fmt(s.get("bonus_rate_per_day") or ZERO)} {cur}/يوم؛
الحد الأقصى {fmt(s["bonus_cap"]) if s.get("bonus_cap") is not None else "بدون حد مسجل في العقد"}.</p>
<table><tr><th>مدفوع افتتاحي Opening paid</th><th>هذا المستخلص This claim</th>
<th>تراكمي Cumulative</th><th>الحد الأقصى Cap</th></tr>
<tr><td class='num'>{fmt(bonus_opening)}</td><td class='num'>{fmt(bonus_this)}</td>
<td class='num'>{fmt(bonus_cum)}</td>
<td class='num'>{fmt(s["bonus_cap"]) if s.get("bonus_cap") is not None else "بدون حد"}</td></tr></table>
<h3>كشف المبالغ المحجوزة — Withholding statement (GCC 44.7–44.9)</h3>
<table><tr><th>محتجَز افتتاحي Opening held</th>
<th>محجوز هذا المستخلص Withheld</th>
<th>مفرج عنه هذا المستخلص Released</th>
<th>محتجَز ختامي Closing held</th></tr>
<tr><td class='num'>{fmt(withholding_opening)}</td>
<td class='num'>{fmt(withholding_withheld)}</td>
<td class='num'>{fmt(withholding_released)}</td>
<td class='num'>{fmt(withholding_held)}</td></tr></table>"""

    def _final_closing_block(self, contract: Row, claim: Row, result: Row) -> str:
        if not claim["is_final"]:
            return ""
        s = result["summary"]
        cur = esc(contract["currency"])
        withholding_held = Decimal(s.get("withholding_held_cum") or ZERO)
        future_total = s["net_paid_cum"] + s["retention_held_cum"] + withholding_held
        paid = paid_actually(self.store, claim["contract_id"], claim["number"])
        # Earlier consultant deductions: resolved when the item's
        # certified cumulative quantity has caught up with what was
        # claimed when the deduction was recorded (rectified and
        # re-measured), otherwise still outstanding with its reason.
        meta = result.get("meta", {})
        if "project_deductions" in meta:
            deduction_rows = [
                f"<tr><td>مستخلص {d['claim_number']}</td>"
                f"<td>{esc(d['item_code'] or '—')}</td>"
                f"<td class='num'>{fmt_qty(d['qty_deducted'])}</td>"
                f"<td class='num'>{fmt(d['amount_deducted'])}</td>"
                f"<td>{esc(d['reason'])}</td>"
                f"<td>{'اتحلّت: الكمية أعيد تنفيذها وحصرها واعتمادها — resolved by rectification and re-measurement' if d['resolved'] else 'لسه قائمة — outstanding'}</td></tr>"
                for d in meta["project_deductions"]
            ]
            deductions_table = (
                "<table><tr><th>المستخلص</th><th>البند</th><th>كمية</th>"
                "<th>مبلغ</th><th>السبب</th><th>الحالة</th></tr>" + "".join(deduction_rows) + "</table>"
                if deduction_rows
                else "<p>مفيش خصومات استشاري مسجلة — no consultant deductions.</p>"
            )
            return f"""
<h2>{"أرقام صرف باقي المحتجز — Retention-release closing numbers" if claim["is_final"] == 2 else "أرقام الإقفال الختامية — Final closing numbers"}</h2>
<table><tr><th>البيان</th><th>المبلغ ({cur})</th></tr>
<tr><td>قيمة العقد الفعلية المكتسبة / إجمالي المعتمد تراكميًا —
Final contract value earned / cumulative certified gross</td>
<td class='num'>{fmt(s["gross_cum"])}</td></tr>
<tr><td>صافي المعتمد — Net certified شامل هذا المستخلص</td>
<td class='num'>{fmt(s["net_paid_cum"])}</td></tr>
<tr><td>المدفوع فعلًا — Actually paid</td>
<td class='num'>{fmt(paid)}</td></tr>
<tr><td>الباقي — Remaining</td>
<td class='num'>{fmt(s["net_paid_cum"] - paid)}</td></tr>
<tr><td>محتجز لسه محتجَز — Retention still held</td>
<td class='num'>{fmt(s["retention_held_cum"])}</td></tr>
<tr><td>مبالغ محجوزة لسه محتجَزة — Withholding still held</td>
<td class='num'>{fmt(withholding_held)}</td></tr>
<tr><td>إجمالي ما سيصل للمقاول بعد صرف باقي المحتجز والإفراج عن الحجوزات —
Total after the remaining retention and withholding are released</td>
<td class='num'>{fmt(future_total)}</td></tr></table>
<h3>خصومات الاستشاري عبر المشروع — Consultant deductions</h3>
{deductions_table}"""
        latest = {line["code"]: line["cum_qty"] for line in result["lines"]}
        deduction_rows = []
        for other in self.store.list_claims(contract["id"]):
            for deduction in self.store.list_deductions(other["id"]):
                code = deduction["item_code"]
                resolved = self._deduction_resolved(other, deduction, latest)
                deduction_rows.append(
                    f"<tr><td>مستخلص {other['number']}</td>"
                    f"<td>{esc(code or '—')}</td>"
                    f"<td class='num'>{fmt_qty(deduction['qty_deducted'])}</td>"
                    f"<td class='num'>{fmt(deduction['amount_deducted'])}</td>"
                    f"<td>{esc(deduction['reason'])}</td>"
                    f"<td>{'اتحلّت: الكمية أعيد تنفيذها وحصرها واعتمادها — resolved by rectification and re-measurement' if resolved else 'لسه قائمة — outstanding'}</td></tr>"
                )
        deductions_table = (
            "<table><tr><th>المستخلص</th><th>البند</th><th>كمية</th>"
            "<th>مبلغ</th><th>السبب</th><th>الحالة</th></tr>" + "".join(deduction_rows) + "</table>"
            if deduction_rows
            else "<p>مفيش خصومات استشاري مسجلة — no consultant deductions.</p>"
        )
        return f"""
<h2>{"أرقام صرف باقي المحتجز — Retention-release closing numbers" if claim["is_final"] == 2 else "أرقام الإقفال الختامية — Final closing numbers"}</h2>
<table><tr><th>البيان</th><th>المبلغ ({cur})</th></tr>
<tr><td>قيمة العقد الفعلية المكتسبة / إجمالي المعتمد تراكميًا —
Final contract value earned / cumulative certified gross</td>
<td class='num'>{fmt(s["gross_cum"])}</td></tr>
<tr><td>صافي المعتمد — Net certified شامل هذا المستخلص</td>
<td class='num'>{fmt(s["net_paid_cum"])}</td></tr>
<tr><td>المدفوع فعلًا — Actually paid</td>
<td class='num'>{fmt(paid)}</td></tr>
<tr><td>الباقي — Remaining</td>
<td class='num'>{fmt(s["net_paid_cum"] - paid)}</td></tr>
<tr><td>محتجز لسه محتجَز — Retention still held</td>
<td class='num'>{fmt(s["retention_held_cum"])}</td></tr>
<tr><td>مبالغ محجوزة لسه محتجَزة — Withholding still held</td>
<td class='num'>{fmt(withholding_held)}</td></tr>
<tr><td>إجمالي ما سيصل للمقاول بعد صرف باقي المحتجز والإفراج عن الحجوزات —
Total after the remaining retention and withholding are released</td>
<td class='num'>{fmt(future_total)}</td></tr></table>
<h3>خصومات الاستشاري عبر المشروع — Consultant deductions</h3>
{deductions_table}"""

    def _audit_block(self, contract_id: int) -> str:
        entries = self.store.list_audit(contract_id)
        if not entries:
            return ""
        rows = "".join(
            f"<tr><td>{esc(e['created_at'])}</td><td>{esc(e['action'])}</td><td>{esc(e['details'])}</td></tr>"
            for e in entries
        )
        total = self.store.count_audit(contract_id)
        note = ""
        if total > len(entries):
            note = (
                f"<p><small>أحدث {len(entries)} من أصل {total} — "
                f"showing the latest {len(entries)} of {total} audit "
                "entries; older entries are recorded but not shown "
                "here.</small></p>"
            )
        return f"""
<h2>سجل التعديلات — Audit trail</h2>
{note}<table><tr><th>الوقت</th><th>الإجراء</th><th>التفاصيل</th></tr>{rows}</table>"""

    def _position_block(self, contract: Row) -> str:
        """Claimed / certified / deducted / held, answerable any time."""
        previous, _ = self.store.previous_position(contract["id"])
        claims = self.store.list_claims(contract["id"])
        claimed_cum = None
        deducted_total = ZERO
        qty_value_total = ZERO
        rates = {item["code"]: Decimal(item["rate"]) for item in self.store.list_items(contract["id"])}
        for claim in claims:
            snapshot = self._snapshot(claim, "claimed")
            if snapshot:
                claimed_cum = snapshot["summary"]["gross_cum"]
            deductions = self.store.list_deductions(claim["id"])
            # Amount-only deductions are money deducted; quantity
            # deductions count once at their value, already removed
            # from certified gross, never as a second money deduction.
            deducted_total += sum(
                (Decimal(d["amount_deducted"]) for d in deductions if not Decimal(d["qty_deducted"])), ZERO
            )
            claimed_lines = (
                {line["code"]: self._line_with_prev_parts(claim, line) for line in snapshot["lines"]}
                if snapshot
                else {}
            )
            qty_value_total += qty_deduction_value(deductions, claimed_lines, rates, contract["rounding_rule"])
        deducted_total += qty_value_total
        if not claims:
            return ""
        paid = paid_actually(self.store, contract["id"])
        cur = esc(contract["currency"])
        return f"""
<div class='card'><h2>موقف العقد — Contract position</h2>
<p>المطلوب تراكميًا (آخر مستخلص مقدّم):
<span class='num'>{fmt(claimed_cum) if claimed_cum is not None else "—"}</span> |
المعتمد تراكميًا: <span class='num'>{fmt(previous["gross_cum"])}</span> |
خصومات الاستشاري المسجلة: <span class='num'>{fmt(deducted_total)}</span>{f" (منها قيمة خصم كمية <span class='num'>{fmt(qty_value_total)}</span> اتخصمت خلاص من الإجمالي — quantity deduction value already removed from the total)" if qty_value_total else ""} |
المحتجز المحتجَز: <span class='num'>{fmt(previous["retention_held_cum"])}</span> |
مبالغ محجوزة محتجَزة: <span class='num'>{fmt(previous.get("withholding_held_cum") or ZERO)}</span> |
الدفعة المستردة تراكميًا:
<span class='num'>{fmt(previous["advance_recovered_cum"])}</span> |
غرامة التأخير المخصومة:
<span class='num'>{fmt(previous["ld_deducted_cum"])}</span> |
صافي المعتمد — Net certified: <span class='num'>{fmt(previous["net_paid_cum"])}</span> |
المدفوع فعلًا — Actually paid: <span class='num'>{fmt(paid)}</span> |
الباقي — Remaining: <span class='num'>{fmt(previous["net_paid_cum"] - paid)}</span>
{cur}</p></div>"""
