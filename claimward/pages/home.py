"""Home page handler."""

from __future__ import annotations

from ..domain import ADVANCE_RECOVERY_METHODS, RETENTION_RELEASE_MODES
from ..money import ROUNDING_RULES, fmt
from .common import PageHost, Response, _price_fields, _rule_source_links, _select, esc, page


class HomeMixin(PageHost):
    def home(self) -> Response:
        contracts = self.store.list_contracts()
        rows = "".join(
            f"<tr><td><a href='/contracts/{c['id']}'>{esc(c['name'])}</a></td>"
            f"<td>{esc(c['project'])}</td><td>{esc(c['owner'])}</td>"
            f"<td>{esc(c['currency'])}</td>"
            f"<td class='num'>{fmt(c['contract_amount'])}</td></tr>"
            for c in contracts
        )
        listing = (
            "<table><tr><th>Contract</th><th>Project</th>"
            "<th>Owner</th><th>Currency</th>"
            f"<th>Amount</th></tr>{rows}</table>"
            if contracts
            else "<p>No contracts yet; create the first one below.</p>"
        )
        body = f"""
<h1>Claimward — Monthly payment claims</h1>
<p>The contractor technical-office program: bill of quantities, monthly
measurement, approved variation orders, a claim with retention, advance
recovery, delay damages and the consultant's deduction — and the next
claim starts from the certified figures, not the claimed ones.</p>
{listing}
<p><a href='/portfolio'>Portfolio</a> | <a href='/workload'>Workload</a> | <a href='/report'>Quarterly / annual report</a> |
<a href='/backup'>Backup download</a></p>
<div class='card'><h2>Restore backup</h2>
<p><small>Restore verifies the file's integrity and warns if the backup
is older than current certified work (rollback); explicit confirmation
is required.</small></p>
<form method='post' action='/restore' enctype='multipart/form-data'>
<input type='file' name='backup_file' required>
<label><input type='checkbox' name='confirm_rollback' value='1'>
confirm rollback</label>
<button>Restore</button></form></div>
<div class='card'><h2>New contract</h2>
<p><small>Every percentage and rate comes from your signed contract; nothing is
pre-filled or assumed.</small></p>
<form method='post' action='/contracts'>
<div class='grid'>
<div><label>Contract name *</label>
<input name='name' required></div>
<div><label>Project</label><input name='project'></div>
<div><label>Owner</label><input name='owner'></div>
<div><label>Consultant</label><input name='consultant'></div>
<div><label>Current technical-office engineer</label>
<input name='engineer'></div>
<div><label>Fiscal year start month *</label>
{_select("fiscal_year_start_month", [(str(m), f"{m}") for m in range(1, 13)])}
<small>Your named setting for quarterly reports; never assumed.</small></div>
<div><label>Contract number</label>
<input name='contract_number'></div>
<div><label>Contractor</label><input name='contractor'></div>
<div><label>Contractor address</label>
<input name='contractor_address'></div>
<div><label>Payee (if different)</label>
<input name='payee'></div>
<div><label>Contact</label>
<input name='contact'></div>
<div><label>Country *</label>
<input name='country' required placeholder='Contract country'>
<small>Your named setting per contract; never assumed.</small></div>
<div><label>Currency * (example: EGP)</label>
<input name='currency' required placeholder='Contract currency'></div>
<div><label>Contract rule set *</label>
{
            _select(
                "rule_set",
                [
                    (
                        "World Bank SPD Small Works (September 2025)",
                        "World Bank SPD Small Works — September 2025 (latest)",
                    ),
                    ("World Bank SPD Small Works (Dec 2019)", "World Bank SPD Small Works — December 2019"),
                    (
                        "FAR construction clauses (52.232-5 / 52.232-27)",
                        "FAR 52.232-5 / 52.232-27 — US construction clauses",
                    ),
                    ("other", "other (name it)"),
                ],
            )
        }
{_rule_source_links()}</div>
<div><label>Original contract amount *</label>
<input name='contract_amount' required inputmode='decimal'></div>
<div><label>Completion date</label>
<input name='completion_date' placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
<div><label>Retention % *</label>
<input name='retention_pct' required inputmode='decimal'
 placeholder='From your contract — write 0 if there is no retention'></div>
<div><label>Retention release *</label>
{_select("retention_release_mode", list(RETENTION_RELEASE_MODES.items()))}</div>
<div><label>Advance payment *</label>
{
            _select(
                "advance_kind",
                [
                    ("percent", "% of contract amount"),
                    ("amount", "fixed amount"),
                    ("none", "no advance payment"),
                ],
            )
        }</div>
<div><label>Advance value (% or amount)</label>
<input name='advance_value' inputmode='decimal'></div>
<div><label>Advance recovery method *</label>
{_select("advance_recovery_method", list(ADVANCE_RECOVERY_METHODS.items()))}</div>
<div><label>Recovery value (% of current, or number of instalments)</label>
<input name='advance_recovery_value' inputmode='decimal'></div>
<div><label>Delay damages rate *</label>
{
            _select(
                "ld_rate_kind",
                [
                    ("amount_per_day", "amount per day"),
                    ("percent_per_day", "% per day"),
                    ("none", "no delay damages"),
                ],
            )
        }</div>
<div><label>Damages rate value</label>
<input name='ld_rate_value' inputmode='decimal'></div>
<div><label>Delay damages cap *</label>
{
            _select(
                "ld_cap_kind",
                [
                    ("amount", "maximum amount"),
                    ("percent", "% of contract value"),
                    ("none", "no cap in the contract"),
                ],
            )
        }</div>
<div><label>Cap value</label>
<input name='ld_cap_value' inputmode='decimal'></div>
<div><label>Percentage basis *</label>
{
            _select(
                "ld_cap_basis",
                [
                    ("original", "original contract amount"),
                    ("revised", "revised value"),
                ],
            )
        }</div>
<div><label>Defects liability period (days) *</label>
<input name='defects_liability_days' inputmode='numeric'
 placeholder='In days as in PCC 38.1 of your contract — write 0 if there is no defects period'>
<small>The PCC for GCC 38.1
states the defects liability period as an exact number of days; enter
that number from your signed contract.</small></div>
<div><label>Or defects liability period (months)</label>
<input name='defects_liability_months' inputmode='numeric'
 placeholder='Only for contracts recorded in months — one of the two, not both'></div>
<div><label>Early-completion bonus (GCC 52.1)</label>
{
            _select(
                "bonus_rate_kind",
                [
                    ("amount_per_day", "amount per early calendar day"),
                    ("percent_per_day", "% of final contract price per day"),
                    ("none", "no bonus in the contract"),
                ],
                required=False,
            )
        }
<small>leave blank if not recorded yet; never guessed or copied from damages.</small></div>
<div><label>Bonus rate value</label>
<input name='bonus_rate_value' inputmode='decimal'></div>
<div><label>Bonus cap</label>
{
            _select(
                "bonus_cap_kind",
                [
                    ("amount", "maximum amount"),
                    ("percent", "% of final contract price"),
                    ("none", "no cap in the contract"),
                ],
                required=False,
            )
        }</div>
<div><label>Bonus cap value</label>
<input name='bonus_cap_value' inputmode='decimal'></div>
<div><label>Bonus percentage basis</label>
{
            _select(
                "bonus_cap_basis",
                [
                    ("original", "original contract amount"),
                    ("revised", "revised/final contract price"),
                ],
                required=False,
            )
        }</div>
<div><label>Payment due days after certificate *</label>
<input name='payment_due_days' required inputmode='numeric'
 placeholder='From your contract, example 28 in GCC 45.1'></div>
<div><label>Overrun re-rating rule *</label>
{
            _select(
                "rerate_mode",
                [
                    (
                        "adjustment_decision",
                        "adjusted rate by approved decision past both thresholds (GCC 41.1)",
                    ),
                    ("no_adjustment", "no re-rating in this contract"),
                ],
            )
        }</div>
<div><label>Quantity-difference threshold %</label>
<input name='rerate_qty_threshold_pct' inputmode='decimal'
 placeholder='From your contract, example 25 in GCC 41.1'></div>
<div><label>Change-value threshold % of initial contract price</label>
<input name='rerate_value_threshold_pct' inputmode='decimal'
 placeholder='From your contract, example 1 in GCC 41.1'></div>
{_price_fields()}
<div><label>Rounding rule *</label>
{_select("rounding_rule", list(ROUNDING_RULES.items()))}</div>
</div>
<p><button type='submit'>Create contract</button></p>
</form></div>"""
        return page("Monthly payment claims", body)
