"""Contract settings page and updates."""

from __future__ import annotations

from ..domain import ADVANCE_RECOVERY_METHODS, RETENTION_RELEASE_MODES, stale_price_index_errors
from ..money import ROUNDING_RULES, fmt
from ..store_undo import HISTORY_SETTINGS
from .common import Form, PageHost, Response, _first, _price_fields, _rule_source_links, _select, error_page, esc, page


class ContractSettingsMixin(PageHost):
    def settings_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["العقد غير موجود"], status=404)
        c = contract
        frozen = [
            cl for cl in self.store.list_claims(contract_id) if cl["status"] in ("submitted", "certified", "superseded")
        ]
        payments = self.store.list_payments(contract_id)
        currency_confirm = ""
        if frozen or payments:
            currency_confirm = f"""
<div class='warn'><label><input type='checkbox'
 name='confirm_currency_change' value='1'> أؤكد تغيير العملة من
{esc(c["currency"])} لو غيّرتها فوق: فيه {len(frozen)} مستخلص
مقدّم/معتمد و{len(payments)} دفعة مسجلة بأرقام مجمّدة
بـ{esc(c["currency"])}، وتغيير العملة هيعيد تسمية التاريخ ده
في المحفظة (الـCSV المعتمد بيحتفظ بـ{esc(c["currency"])}).
علّم هنا بس لو عملة العقد نفسها كانت متسجلة غلط —
confirm_currency_change: changing the currency relabels
{len(frozen)} submitted/certified claim(s) and {len(payments)}
recorded payment(s) frozen in {esc(c["currency"])}; tick only
if the contract currency itself was recorded wrong.</label></div>"""
        history_confirm = ""
        if frozen or payments:
            history_confirm = f"""
<div class='warn'><label><input type='checkbox'
 name='confirm_settings_history_change' value='1'> أؤكد تغيير
إعدادات العقد اللي اتحسب بيها التاريخ المجمّد (قيمة العقد، تاريخ
الإتمام، المحتجز، الدفعة المقدمة واستردادها، غرامة التأخير وحدها،
فترة العيوب، استحقاق الدفع، التقريب، شهر بداية السنة المالية،
نظام العقد، قاعدة إعادة التسعير وحدّاها) لو غيّرت أي واحدة منها:
فيه {len(frozen)} مستخلص مقدّم/معتمد و{len(payments)} دفعة
مسجلة بأرقام مجمّدة بالإعدادات الحالية، والتغيير هيعيد تسمية
التاريخ ده (قيمة العقد بتتطبع كقيمة أصلية في المحفظة) مع إن
الأرقام المعتمدة نفسها ثابتة. علّم هنا بس لو إعدادات العقد نفسها
كانت متسجلة غلط —
confirm_settings_history_change: changing the contract amount,
completion date, retention, advance, delay damages, defects
period, payment due days, rounding, fiscal-year start month,
rule set or the rerate rule and its thresholds after
{len(frozen)} submitted/certified claim(s) and {len(payments)}
recorded payment(s) relabels history frozen under the current
settings; tick only if the contract settings themselves were
recorded wrong.</label></div>"""
        body = f"""
<p><a href='/contracts/{contract_id}'>← {esc(c["name"])}</a></p>
<h1>تصحيح إعدادات العقد — Correct contract settings</h1>
<p><small>التصحيح بيأثر على المسودات والمستخلصات الجاية؛ المستخلصات
المقدّمة والمعتمدة أرقامها مجمّدة ومش هتتغير، وهيظهر لك أثر التغيير على المسودات
بعد الحفظ. Submitted and certified claims keep their frozen figures;
the effect on drafts is shown after saving.</small></p>
<form method='post' action='/contracts/{contract_id}/settings'>
<div class='grid'>
<div><label>اسم العقد *</label><input name='name' required
 value='{esc(c["name"])}'></div>
<div><label>المشروع</label><input name='project'
 value='{esc(c["project"])}'></div>
<div><label>المالك</label><input name='owner' value='{esc(c["owner"])}'></div>
<div><label>الاستشاري</label><input name='consultant'
 value='{esc(c["consultant"])}'></div>
<div><label>مهندس المكتب الفني الحالي</label><input name='engineer'
 value='{esc(c.get("engineer") or "")}'></div>
<div><label>شهر بداية السنة المالية *</label>
{
            _select(
                "fiscal_year_start_month",
                [(str(m), f"{m}") for m in range(1, 13)],
                str(c.get("fiscal_year_start_month") or ""),
            )
        }</div>
<div><label>رقم العقد</label><input name='contract_number'
 value='{esc(c.get("contract_number") or "")}'></div>
<div><label>المقاول</label><input name='contractor'
 value='{esc(c.get("contractor") or "")}'></div>
<div><label>عنوان المقاول</label><input name='contractor_address'
 value='{esc(c.get("contractor_address") or "")}'></div>
<div><label>المستفيد من الدفع</label><input name='payee'
 value='{esc(c.get("payee") or "")}'></div>
<div><label>جهة الاتصال</label><input name='contact'
 value='{esc(c.get("contact") or "")}'></div>
<div><label>البلد — Country *</label><input name='country' required
 value='{esc(c.get("country") or "")}'></div>
<div><label>العملة *</label><input name='currency' required
 value='{esc(c["currency"])}'></div>
{currency_confirm}
<div><label>نظام العقد *</label>
{
            _select(
                "rule_set",
                [
                    ("World Bank SPD Small Works (September 2025)", "World Bank SPD Small Works — سبتمبر 2025"),
                    ("World Bank SPD Small Works (Dec 2019)", "World Bank SPD Small Works — ديسمبر 2019"),
                    ("FAR construction clauses (52.232-5 / 52.232-27)", "FAR 52.232-5 / 52.232-27"),
                    ("other", "نظام آخر / other"),
                ],
                c["rule_set"],
            )
        }
{_rule_source_links()}</div>
{history_confirm}
<div><label>قيمة العقد الأصلية *</label>
<input name='contract_amount' required value='{esc(c["contract_amount"])}'></div>
<div><label>تاريخ الإتمام</label><input name='completion_date'
 value='{esc(c["completion_date"])}'></div>
<div><label>نسبة المحتجز % *</label>
<input name='retention_pct' required value='{esc(c["retention_pct"])}'></div>
<div><label>صرف المحتجز *</label>
{_select("retention_release_mode", list(RETENTION_RELEASE_MODES.items()), c["retention_release_mode"])}</div>
<div><label>الدفعة المقدمة *</label>
{_select("advance_kind", [("percent", "نسبة %"), ("amount", "مبلغ"), ("none", "مفيش")], c["advance_kind"])}</div>
<div><label>قيمة الدفعة</label>
<input name='advance_value' value='{esc(c["advance_value"] or "")}'></div>
<div><label>طريقة الاسترداد *</label>
{_select("advance_recovery_method", list(ADVANCE_RECOVERY_METHODS.items()), c["advance_recovery_method"])}</div>
<div><label>قيمة الاسترداد</label>
<input name='advance_recovery_value'
 value='{esc(c["advance_recovery_value"] or "")}'></div>
<div><label>غرامة التأخير *</label>
{
            _select(
                "ld_rate_kind",
                [("amount_per_day", "مبلغ/يوم"), ("percent_per_day", "%/يوم"), ("none", "مفيش")],
                c["ld_rate_kind"],
            )
        }</div>
<div><label>معدل الغرامة</label>
<input name='ld_rate_value' value='{esc(c["ld_rate_value"] or "")}'></div>
<div><label>حد الغرامة *</label>
{_select("ld_cap_kind", [("amount", "مبلغ"), ("percent", "%"), ("none", "بدون حد")], c["ld_cap_kind"])}</div>
<div><label>قيمة الحد</label>
<input name='ld_cap_value' value='{esc(c["ld_cap_value"] or "")}'></div>
<div><label>أساس النسب *</label>
{_select("ld_cap_basis", [("original", "القيمة الأصلية"), ("revised", "بعد أوامر التغيير")], c["ld_cap_basis"])}</div>
<div><label>فترة ضمان العيوب (يوم، PCC 38.1) *</label>
<input name='defects_liability_days'
 value='{esc(c.get("defects_liability_days") or "")}'></div>
<div><label>أو فترة ضمان العيوب (شهر)</label>
<input name='defects_liability_months'
 value='{esc(c.get("defects_liability_months") or "")}'></div>
<div><label>مكافأة الإنهاء المبكر (GCC 52.1)</label>
{
            _select(
                "bonus_rate_kind",
                [("amount_per_day", "مبلغ/يوم بدري"), ("percent_per_day", "%/يوم بدري"), ("none", "مفيش مكافأة")],
                c.get("bonus_rate_kind") or "",
                required=False,
            )
        }
<small>فاضية = مش مسجلة، مش معناها مفيش — blank means not recorded, not none.</small></div>
<div><label>معدل المكافأة</label>
<input name='bonus_rate_value' value='{esc(c.get("bonus_rate_value") or "")}'></div>
<div><label>حد المكافأة</label>
{
            _select(
                "bonus_cap_kind",
                [("amount", "مبلغ"), ("percent", "%"), ("none", "بدون حد")],
                c.get("bonus_cap_kind") or "",
                required=False,
            )
        }</div>
<div><label>قيمة حد المكافأة</label>
<input name='bonus_cap_value' value='{esc(c.get("bonus_cap_value") or "")}'></div>
<div><label>أساس نسبة المكافأة</label>
{
            _select(
                "bonus_cap_basis",
                [("original", "القيمة الأصلية"), ("revised", "السعر النهائي بعد أوامر التغيير")],
                c.get("bonus_cap_basis") or "",
                required=False,
            )
        }</div>
<div><label>استحقاق الدفع بعد الشهادة (يوم) *</label>
<input name='payment_due_days' required
 value='{esc(c.get("payment_due_days") or "")}'></div>
<div><label>قاعدة إعادة التسعير *</label>
{
            _select(
                "rerate_mode",
                [
                    ("adjustment_decision", "تعديل بقرار معتمد بعد الحدين (GCC 41.1)"),
                    ("no_adjustment", "مفيش إعادة تسعير"),
                ],
                c.get("rerate_mode") or "",
            )
        }</div>
<div><label>حد اختلاف الكمية %</label>
<input name='rerate_qty_threshold_pct'
 value='{esc(c.get("rerate_qty_threshold_pct") or "")}'></div>
<div><label>حد قيمة التغيير %</label>
<input name='rerate_value_threshold_pct'
 value='{esc(c.get("rerate_value_threshold_pct") or "")}'></div>
{_price_fields(c)}
<div><label>قاعدة التقريب *</label>
{_select("rounding_rule", list(ROUNDING_RULES.items()), c["rounding_rule"])}</div>
</div>
<p><button type='submit'>حفظ التصحيح وعرض أثره — Save and show effect</button></p>
</form>"""
        return page("إعدادات العقد", body)

    def update_settings(self, contract_id: int, form: Form) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["العقد غير موجود"], status=404)
        fields, errors = self._validate_contract_form(form, exclude_contract_id=contract_id)
        if errors:
            return error_page(errors, f"/contracts/{contract_id}/settings")
        drafts = [cl for cl in self.store.list_claims(contract_id) if cl["status"] == "draft"]
        before = {}
        for draft in drafts:
            _, result = self.compute_for_claim(draft)
            before[draft["id"]] = result["summary"]["net_current"]
        changed = [key for key in fields if str(fields[key] or "") != str(contract.get(key) or "")]
        if _first(form, "confirm_currency_change") == "1":
            fields["confirm_currency_change"] = "1"
        if _first(form, "confirm_settings_history_change") == "1":
            fields["confirm_settings_history_change"] = "1"
        try:
            self.store.update_contract_settings(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/settings")
        audit_detail = ", ".join(changed)
        for key in HISTORY_SETTINGS:
            if key in changed:
                audit_detail += f"; {key} {contract.get(key)} -> {fields[key]}" + (
                    " (explicit confirm_settings_history_change)"
                    if fields.get("confirm_settings_history_change")
                    else ""
                )
        if "currency" in changed:
            audit_detail += (
                f"; currency {contract.get('currency')} -> {fields['currency']} (explicit confirm_currency_change)"
            )
        self.store.audit(contract_id, "settings_corrected", audit_detail)
        effect_rows = []
        updated = self.store.get_contract(contract_id)
        for draft in drafts:
            _, result = self.compute_for_claim(draft)
            after = result["summary"]["net_current"]
            stale = stale_price_index_errors(updated, draft["period_from"], draft["period_to"])
            effect_rows.append(
                f"<li>مسودة مستخلص {draft['number']}: الصافي كان "
                f"{fmt(before[draft['id']])} وبقى {fmt(after)}"
                + ("<br><strong>" + "<br>".join(esc(e) for e in stale) + "</strong>" if stale else "")
                + "</li>"
            )
        body = f"""
<h1>اتحفظ تصحيح الإعدادات — Settings corrected</h1>
<div class='ok'><p>اللي اتغيّر: {esc(", ".join(changed) or "لا شيء")}</p>
<p>أثر التغيير على المسودات:</p>
<ul>{"".join(effect_rows) or "<li>مفيش مسودات</li>"}</ul>
<p>المستخلصات المقدّمة والمعتمدة أرقامها مجمّدة زي ما هي؛ التصحيح
بيأثر على المسودات والمستخلصات الجاية بس.</p></div>
<p><a href='/contracts/{contract_id}'>← العقد</a></p>"""
        return page("تصحيح الإعدادات", body)
