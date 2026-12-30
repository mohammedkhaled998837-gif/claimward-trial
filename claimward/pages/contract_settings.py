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
            return error_page(["Contract not found"], status=404)
        c = contract
        frozen = [
            cl for cl in self.store.list_claims(contract_id) if cl["status"] in ("submitted", "certified", "superseded")
        ]
        payments = self.store.list_payments(contract_id)
        currency_confirm = ""
        if frozen or payments:
            currency_confirm = f"""
<div class='warn'><label><input type='checkbox'
 name='confirm_currency_change' value='1'> I confirm changing the
currency from {esc(c["currency"])} if you changed it above —
confirm_currency_change: changing the currency relabels
{len(frozen)} submitted/certified claim(s) and {len(payments)}
recorded payment(s) frozen in {esc(c["currency"])}; tick only
if the contract currency itself was recorded wrong.
The relabelling is in the portfolio; the certified CSV keeps
{esc(c["currency"])}.</label></div>"""
        history_confirm = ""
        if frozen or payments:
            history_confirm = f"""
<div class='warn'><label><input type='checkbox'
 name='confirm_settings_history_change' value='1'> I confirm changing
the contract settings the frozen history was calculated with, if you
changed any of them —
confirm_settings_history_change: changing the contract amount,
completion date, retention, advance, delay damages, defects
period, payment due days, rounding, fiscal-year start month,
rule set or the rerate rule and its thresholds after
{len(frozen)} submitted/certified claim(s) and {len(payments)}
recorded payment(s) relabels history frozen under the current
settings; tick only if the contract settings themselves were
recorded wrong. The advance recovery and the delay-damages cap are
included in those settings; the contract amount is printed as the
original value in the portfolio, although the certified figures
themselves stay fixed.</label></div>"""
        body = f"""
<p><a href='/contracts/{contract_id}'>← {esc(c["name"])}</a></p>
<h1>Correct contract settings</h1>
<p><small>The correction affects drafts and future claims.
Submitted and certified claims keep their frozen figures;
the effect on drafts is shown after saving.</small></p>
<form method='post' action='/contracts/{contract_id}/settings'>
<div class='grid'>
<div><label>Contract name *</label><input name='name' required
 value='{esc(c["name"])}'></div>
<div><label>Project</label><input name='project'
 value='{esc(c["project"])}'></div>
<div><label>Owner</label><input name='owner' value='{esc(c["owner"])}'></div>
<div><label>Consultant</label><input name='consultant'
 value='{esc(c["consultant"])}'></div>
<div><label>Current technical-office engineer</label><input name='engineer'
 value='{esc(c.get("engineer") or "")}'></div>
<div><label>Fiscal year start month *</label>
{
            _select(
                "fiscal_year_start_month",
                [(str(m), f"{m}") for m in range(1, 13)],
                str(c.get("fiscal_year_start_month") or ""),
            )
        }</div>
<div><label>Contract number</label><input name='contract_number'
 value='{esc(c.get("contract_number") or "")}'></div>
<div><label>Contractor</label><input name='contractor'
 value='{esc(c.get("contractor") or "")}'></div>
<div><label>Contractor address</label><input name='contractor_address'
 value='{esc(c.get("contractor_address") or "")}'></div>
<div><label>Payee</label><input name='payee'
 value='{esc(c.get("payee") or "")}'></div>
<div><label>Contact</label><input name='contact'
 value='{esc(c.get("contact") or "")}'></div>
<div><label>Country *</label><input name='country' required
 value='{esc(c.get("country") or "")}'></div>
<div><label>Currency *</label><input name='currency' required
 value='{esc(c["currency"])}'></div>
{currency_confirm}
<div><label>Contract rule set *</label>
{
            _select(
                "rule_set",
                [
                    ("World Bank SPD Small Works (September 2025)", "World Bank SPD Small Works — September 2025"),
                    ("World Bank SPD Small Works (Dec 2019)", "World Bank SPD Small Works — December 2019"),
                    ("FAR construction clauses (52.232-5 / 52.232-27)", "FAR 52.232-5 / 52.232-27"),
                    ("other", "other"),
                ],
                c["rule_set"],
            )
        }
{_rule_source_links()}</div>
{history_confirm}
<div><label>Original contract amount *</label>
<input name='contract_amount' required value='{esc(c["contract_amount"])}'></div>
<div><label>Completion date</label><input name='completion_date'
 value='{esc(c["completion_date"])}'></div>
<div><label>Retention % *</label>
<input name='retention_pct' required value='{esc(c["retention_pct"])}'></div>
<div><label>Retention release *</label>
{_select("retention_release_mode", list(RETENTION_RELEASE_MODES.items()), c["retention_release_mode"])}</div>
<div><label>Advance payment *</label>
{_select("advance_kind", [("percent", "Percent %"), ("amount", "Amount"), ("none", "None")], c["advance_kind"])}</div>
<div><label>Advance value</label>
<input name='advance_value' value='{esc(c["advance_value"] or "")}'></div>
<div><label>Advance recovery method *</label>
{_select("advance_recovery_method", list(ADVANCE_RECOVERY_METHODS.items()), c["advance_recovery_method"])}</div>
<div><label>Recovery value</label>
<input name='advance_recovery_value'
 value='{esc(c["advance_recovery_value"] or "")}'></div>
<div><label>Delay damages *</label>
{
            _select(
                "ld_rate_kind",
                [("amount_per_day", "Amount/day"), ("percent_per_day", "%/day"), ("none", "None")],
                c["ld_rate_kind"],
            )
        }</div>
<div><label>Damages rate</label>
<input name='ld_rate_value' value='{esc(c["ld_rate_value"] or "")}'></div>
<div><label>Damages cap *</label>
{_select("ld_cap_kind", [("amount", "Amount"), ("percent", "%"), ("none", "No cap")], c["ld_cap_kind"])}</div>
<div><label>Cap value</label>
<input name='ld_cap_value' value='{esc(c["ld_cap_value"] or "")}'></div>
<div><label>Percentage basis *</label>
{
            _select(
                "ld_cap_basis",
                [("original", "Original amount"), ("revised", "After variation orders")],
                c["ld_cap_basis"],
            )
        }</div>
<div><label>Defects liability period (days, PCC 38.1) *</label>
<input name='defects_liability_days'
 value='{esc(c.get("defects_liability_days") or "")}'></div>
<div><label>Or defects liability period (months)</label>
<input name='defects_liability_months'
 value='{esc(c.get("defects_liability_months") or "")}'></div>
<div><label>Early-completion bonus (GCC 52.1)</label>
{
            _select(
                "bonus_rate_kind",
                [("amount_per_day", "Amount/early day"), ("percent_per_day", "%/early day"), ("none", "No bonus")],
                c.get("bonus_rate_kind") or "",
                required=False,
            )
        }
<small>blank means not recorded, not none.</small></div>
<div><label>Bonus rate</label>
<input name='bonus_rate_value' value='{esc(c.get("bonus_rate_value") or "")}'></div>
<div><label>Bonus cap</label>
{
            _select(
                "bonus_cap_kind",
                [("amount", "Amount"), ("percent", "%"), ("none", "No cap")],
                c.get("bonus_cap_kind") or "",
                required=False,
            )
        }</div>
<div><label>Bonus cap value</label>
<input name='bonus_cap_value' value='{esc(c.get("bonus_cap_value") or "")}'></div>
<div><label>Bonus percentage basis</label>
{
            _select(
                "bonus_cap_basis",
                [("original", "Original amount"), ("revised", "Final price after variation orders")],
                c.get("bonus_cap_basis") or "",
                required=False,
            )
        }</div>
<div><label>Payment due days after certificate *</label>
<input name='payment_due_days' required
 value='{esc(c.get("payment_due_days") or "")}'></div>
<div><label>Re-rating rule *</label>
{
            _select(
                "rerate_mode",
                [
                    ("adjustment_decision", "Adjustment by approved decision past both thresholds (GCC 41.1)"),
                    ("no_adjustment", "No re-rating"),
                ],
                c.get("rerate_mode") or "",
            )
        }</div>
<div><label>Quantity-difference threshold %</label>
<input name='rerate_qty_threshold_pct'
 value='{esc(c.get("rerate_qty_threshold_pct") or "")}'></div>
<div><label>Change-value threshold %</label>
<input name='rerate_value_threshold_pct'
 value='{esc(c.get("rerate_value_threshold_pct") or "")}'></div>
{_price_fields(c)}
<div><label>Rounding rule *</label>
{_select("rounding_rule", list(ROUNDING_RULES.items()), c["rounding_rule"])}</div>
</div>
<p><button type='submit'>Save and show effect</button></p>
</form>"""
        return page("Contract settings", body)

    def update_settings(self, contract_id: int, form: Form) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["Contract not found"], status=404)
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
                f"<li>Draft claim {draft['number']}: net was "
                f"{fmt(before[draft['id']])} and became {fmt(after)}"
                + ("<br><strong>" + "<br>".join(esc(e) for e in stale) + "</strong>" if stale else "")
                + "</li>"
            )
        body = f"""
<h1>Settings corrected</h1>
<div class='ok'><p>Changed: {esc(", ".join(changed) or "nothing")}</p>
<p>Effect on drafts:</p>
<ul>{"".join(effect_rows) or "<li>No drafts</li>"}</ul>
<p>Submitted and certified claims keep their frozen figures exactly
as they are; the correction affects only drafts and future claims.</p></div>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>"""
        return page("Correct settings", body)
