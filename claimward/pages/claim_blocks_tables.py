"""Claim-page tables: the summary rows and the BOQ lines table.

Split out of :mod:`claimward.pages.claim_blocks` by job;
``ClaimBlocksMixin`` inherits this mixin, so the rendered page is
unchanged.
"""

from __future__ import annotations

from decimal import Decimal

from ..money import ZERO, Rounding, fmt, fmt_exact, fmt_plain, fmt_qty
from .claim_blocks_calc import paid_actually, printed_claim_totals, qty_deduction_value
from .common import PageHost, Row, esc


class ClaimBlocksTablesMixin(PageHost):
    def _summary_rows(self, contract: Row, summary: Row, result: Row | None = None, claim: Row | None = None) -> str:
        cur = esc(contract["currency"])
        # A zero withheld figure states why it is zero beside the
        # number, never a bare 0.00: final claim under the chosen
        # release rule, a retention-release claim, a recorded 0%
        # rate, or no gross this claim.  Under rule_set 'other' the
        # rule is the one the user chose in the contract settings;
        # no regime rule or percentage is imposed or cited.
        withheld_reason = ""
        if Decimal(summary["retention_withheld"]) == 0:
            is_final = (claim or {}).get("is_final")
            mode = contract.get("retention_release_mode")
            if is_final == 2:
                withheld_reason = (
                    " — zero "
                    "because this is the retention-release claim: "
                    "nothing new is withheld and the held balance "
                    "is released"
                )
            elif is_final and mode == "half_at_completion":
                withheld_reason = (
                    " — zero because this is the "
                    "final claim and the contract release rule "
                    "releases half at completion: nothing new is "
                    "withheld"
                )
            elif Decimal(summary["retention_pct"]) == 0:
                withheld_reason = " — zero because the recorded contract retention rate is 0%, as entered"
            elif Decimal(summary["gross_current"]) == 0:
                withheld_reason = " — zero because this claim's gross is zero, so there is nothing to withhold from"
            else:
                withheld_reason = " — zero: the percentage of this claim's gross comes to zero"
            if contract.get("rule_set") == "other":
                withheld_reason += (
                    " — contract regime 'other': your chosen "
                    "rule from the contract settings; no rate or "
                    "rule was imposed"
                )
        rows = [
            ("Previous certified gross", summary["gross_prev"]),
            (
                "Gross before price adjustment",
                summary.get("gross_before_adjustment", summary["gross_current"]),
            ),
            (
                "Price adjustment"
                f"{' (Pc=' + format(summary['price_pc'], 'f') + ')' if summary.get('price_pc') is not None else ''}: "
                f"{summary.get('price_adjustment_label', '')}",
                summary.get("price_adjustment", ZERO),
            ),
            (
                "Materials on site",
                Decimal(summary.get("materials_on_site_cum") or ZERO) - Decimal(summary.get("materials_prev") or ZERO),
            ),
            (
                "Gross this claim",
                summary["gross_current"],
            ),
            ("Cumulative gross", summary["gross_cum"]),
            (
                f"Retention withheld ({fmt_plain(summary['retention_pct'])}%){withheld_reason}",
                -summary["retention_withheld"],
            ),
            ("Retention released", summary["retention_released"]),
            ("Advance recovery", -summary["advance_recovery"]),
            (
                f"Delay damages ({fmt_plain(summary['delay_days_cumulative'])}"
                f" days × {fmt(summary['ld_rate_per_day'])})",
                -summary["ld_this"],
            ),
            (
                f"Early-completion bonus GCC 52.1 ({fmt_plain(summary.get('bonus_eligible_days') or ZERO)}"
                f" eligible days × {fmt(summary.get('bonus_rate_per_day') or ZERO)})",
                Decimal(summary.get("bonus_this") or ZERO),
            ),
            ("Consultant deductions", -summary["other_deductions"]),
            (
                "Withholding held (GCC 44.7–44.9)",
                -Decimal(summary.get("withholding_withheld") or ZERO),
            ),
            (
                "Withholding released",
                Decimal(summary.get("withholding_released") or ZERO),
            ),
            ("NET PAYABLE THIS CLAIM", summary["net_current"]),
        ]
        meta = (result or {}).get("meta", {})
        if meta.get("certified"):
            rates = {line["code"]: Decimal(line["rate"]) for line in (result or {}).get("lines", [])}
            claimed = self._snapshot(claim, "claimed") if claim else None
            claimed_lines = (
                {line["code"]: self._line_with_prev_parts(claim, line) for line in claimed["lines"]}
                if claimed and claim
                else {}
            )
            qty_value = qty_deduction_value(meta.get("deductions", []), claimed_lines, rates, contract["rounding_rule"])
            if qty_value:
                # Already removed from certified gross by the reduced
                # quantity: shown for visibility, never deducted again.
                at = next(i for i, (label, _) in enumerate(rows) if "Consultant deductions" in label) + 1
                rows.insert(
                    at,
                    (
                        "Consultant quantity deduction (already removed from the total; not deducted again)",
                        qty_value,
                    ),
                )
        if Decimal(summary["net_current"]) < 0:
            # A negative net is money already paid beyond the
            # certified position: name it like the subcontractor
            # side does, exact positive amount, totals unchanged.
            rows.append(("Overpaid — amount owed back", -Decimal(summary["net_current"])))
        body = "".join(
            "<tr" + (' style="font-weight:700"' if "NET" in label else "") + ">"
            f"<td>{esc(label)}</td><td class='num'>{fmt(value)}</td></tr>"
            for label, value in rows
        )
        paid = paid_actually(self.store, contract["id"], claim["number"] if claim else None)
        balances = f"""
<p>Retention held cumulatively: <span class='num'>{fmt(summary["retention_held_cum"])}</span>
| Advance: total <span class='num'>{fmt(summary["advance_total"])}</span>,
recovered cumulatively <span class='num'>{fmt(summary["advance_recovered_cum"])}</span>,
balance <span class='num'>{fmt(summary["advance_balance"])}</span>
| Withholding still held:
<span class='num'>{fmt(summary.get("withholding_held_cum") or ZERO)}</span>
| Delay damages deducted cumulatively:
<span class='num'>{fmt(summary["ld_deducted_cum"])}</span>
{f"(cap {fmt(summary['ld_cap'])})" if summary["ld_cap"] is not None else ""}
| Net certified cumulatively including this claim:
<span class='num'>{fmt(summary["net_paid_cum"])}</span> |
Actually paid: <span class='num'>{fmt(paid)}</span> |
Remaining: <span class='num'>{fmt(Decimal(summary["net_paid_cum"]) - paid)}</span>
{cur}</p>"""
        return f"<table><tr><th>Item</th><th>Amount ({cur})</th></tr>{body}</table>{balances}"

    def _lines_table(self, result: Row, contract: Row | None = None, claim: Row | None = None) -> str:
        rows = []
        for line in result["lines"]:
            over = ""
            if line["over_boq_qty"] > 0:
                over_value = line["over_boq_qty"] * line["rate"]
                price_pct = ""
                if contract and Decimal(contract["contract_amount"]):
                    price_pct = f" ({fmt_plain(fmt(over_value / Decimal(contract['contract_amount']) * 100, 2).replace(',', ''))}% of the initial contract amount)"
                over = (
                    f"<div class='over'>Over BOQ by "
                    f"{fmt_qty(line['over_boq_qty'])} "
                    f"({fmt_plain(fmt(line['over_boq_pct'], 2).replace(',', ''))}%), worth "
                    f"{fmt(over_value)}{price_pct} — over BOQ</div>"
                )
            if line.get("gcc41_flag") and line.get("gcc41_final"):
                over += (
                    "<div class='over'>Final quantity past "
                    "both re-rating thresholds; priced at BOQ rate "
                    "until an approved adjusted rate is entered.</div>"
                )
            elif line.get("gcc41_flag"):
                over += (
                    "<div class='over'>"
                    "Re-rating warning: cumulative quantity so far "
                    "is past both thresholds; if this becomes the "
                    "final quantity an approved rate decision will "
                    "be needed. Priced at BOQ rate meanwhile.</div>"
                )
            parts = line.get("rate_parts") or []
            if len(parts) > 1:
                breakdown = " + ".join(
                    f"{fmt_qty(part['qty'])} × {fmt_exact(part['rate'])} = {fmt_exact(part['amount'])}"
                    for part in parts
                )
                over += f"<div class='over'>rate parts: {esc(breakdown)} = {fmt_exact(line['cum_amount'])}</div>"
            if Decimal(line.get("rate_change_difference") or ZERO):
                over += (
                    "<div class='over'>"
                    "rate-change difference on previously certified quantities "
                    f"({esc(line.get('rate_change_label') or '')}): "
                    f"{fmt_exact(line['rate_change_difference'])}</div>"
                )
            rows.append(f"""
<tr><td class='code'>{esc(line["code"])}</td><td>{esc(line["description"])}{over}</td>
<td>{esc(line["unit"])}</td>
<td class='num'>{fmt_qty(line["boq_qty"])}</td>
<td class='num'>{fmt_exact(line["rate"])}</td>
<td class='num'>{fmt_qty(line["prev_cum_qty"])}</td>
<td class='num'>{fmt_exact(line["prev_amount"])}</td>
<td class='num'>{fmt_qty(line["current_qty"])}</td>
<td class='num'>{fmt_exact(line["current_amount"])}</td>
<td class='num'>{fmt_qty(line["cum_qty"])}</td>
<td class='num'>{fmt_exact(line["cum_amount"])}</td></tr>""")
        # Rates and line amounts are shown exactly as exported, never
        # re-rounded for display.  Under a total-only
        # rule the lines stay unrounded, so say so: the exact items
        # total need not match the rounded gross to the piastre.
        note = ""
        if contract and not Rounding(contract["rounding_rule"]).per_line:
            note = (
                "<p>Line "
                "amounts shown exact and unrounded, as in the "
                "export; the items total is their exact sum and "
                "the claim total is rounded by the chosen rule.</p>"
            )
        certified_price_prev = (
            self.store.certified_price_adjustment_total(claim["contract_id"], claim["number"]) if claim else None
        )
        totals = printed_claim_totals(result, certified_price_prev)

        def total_row(label: str, values: list[Decimal], exact: bool = False, bold: bool = False) -> str:
            show = fmt_exact if exact else fmt
            style = " style='font-weight:700'" if bold else ""
            return (
                f"<tr{style}><td colspan='6'>{label}</td>"
                f"<td class='num'>{show(values[0])}</td><td></td>"
                f"<td class='num'>{show(values[1])}</td><td></td>"
                f"<td class='num'>{show(values[2])}</td></tr>"
            )

        return f"""
{note}
<table><tr><th>Item</th><th>Description</th><th>Unit</th>
<th>BOQ quantity</th><th>Rate</th>
<th>Previous quantity</th><th>Previous amount</th>
<th>Current quantity</th><th>Current amount</th>
<th>Cumulative quantity</th><th>Cumulative amount</th></tr>
{"".join(rows)}
{total_row("Items total", totals["items"], exact=True, bold=True)}
{total_row("Materials on site", totals["materials"])}
{total_row("Price adjustment", totals["price"])}
{total_row("Previous rounding difference", totals["rounding"]) if totals["rounding"][0] else ""}
{total_row("Claim total", totals["gross"], bold=True)}
</table>"""
