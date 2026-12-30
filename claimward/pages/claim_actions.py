"""Claim actions: composition of measurement, submission, and
deduction mixins, plus the claim CSV export."""

from __future__ import annotations

import csv
import io
from collections.abc import Iterable
from decimal import Decimal

from ..money import ZERO
from .claim_blocks import paid_actually, printed_claim_totals, qty_deduction_value
from .claim_csv_sections import claim_csv_write_head
from .claim_deductions import ClaimDeductionsMixin
from .claim_measurements import ClaimMeasurementsMixin, _measured_date_error
from .claim_submit import ClaimSubmitMixin
from .claim_withholdings import ClaimWithholdingsMixin, obligation_label
from .common import Response, _safe_csv_cell, error_page

__all__ = ["ClaimActionsMixin", "_measured_date_error"]


class ClaimActionsMixin(ClaimMeasurementsMixin, ClaimSubmitMixin, ClaimDeductionsMixin, ClaimWithholdingsMixin):
    def claim_csv(self, claim_id: int, view: str | None = None) -> Response:
        claim = self.store.get_claim(claim_id)
        if not claim:
            return error_page(["المستخلص غير موجود"], status=404)
        contract = self.store.get_contract(claim["contract_id"])
        claimed_snapshot = self._snapshot(claim, "claimed")
        certified_snapshot = self._snapshot(claim, "certified")
        if view == "claimed":
            if not claimed_snapshot:
                return error_page(["المستخلص لسه ما اتقدّمش — no claimed version yet"], f"/claims/{claim_id}")
            result, position = claimed_snapshot, "CLAIMED المطلوب"
            label = "claimed"
        elif view == "certified":
            if not certified_snapshot:
                return error_page(["المستخلص لسه ما اعتمدش — no certified version yet"], f"/claims/{claim_id}")
            result, position = certified_snapshot, "CERTIFIED المعتمد"
            label = "certified"
        elif certified_snapshot:
            result, position = certified_snapshot, "CERTIFIED المعتمد"
            label = "certified"
        elif claimed_snapshot:
            result, position = claimed_snapshot, "CLAIMED المطلوب"
            label = "claimed"
        else:
            _, result = self.compute_for_claim(claim)
            position, label = "DRAFT مسودة", "draft"
        summary = result["summary"]
        meta = result.get("meta", {})
        contract = meta.get("contract_snapshot") or contract
        revised = Decimal(meta.get("revised_contract_value") or self.store.revised_contract_value(contract))
        out = io.StringIO()
        raw_writer = csv.writer(out)

        class _SafeWriter:
            def writerow(self, row: Iterable[object]) -> None:
                raw_writer.writerow([_safe_csv_cell(v) for v in row])

        writer = _SafeWriter()
        claim_csv_write_head(writer, claim, position, contract, meta, summary, revised, self._previous_delay)
        writer.writerow([])
        writer.writerow(["items"])
        writer.writerow(
            [
                "code",
                "description",
                "unit",
                "boq_qty",
                "rate",
                "prev_qty",
                "prev_amount",
                "current_qty",
                "current_amount",
                "cum_qty",
                "cum_amount",
                "over_boq_qty",
                "rate_parts",
                "rate_change_difference",
                "rate_change_label",
            ]
        )
        for line in result["lines"]:
            writer.writerow(
                [
                    line["code"],
                    line["description"],
                    line["unit"],
                    line["boq_qty"],
                    line["rate"],
                    line["prev_cum_qty"],
                    line["prev_amount"],
                    line["current_qty"],
                    line["current_amount"],
                    line["cum_qty"],
                    line["cum_amount"],
                    line["over_boq_qty"],
                    "; ".join(
                        f"{part['qty']} x {part['rate']} = {part['amount']}" for part in line.get("rate_parts") or []
                    ),
                    line.get("rate_change_difference", ZERO),
                    line.get("rate_change_label", ""),
                ]
            )
        # Printed totals, same lines as the page: items total is the
        # sum of the item lines, then materials on site and price
        # adjustment, then the claim total they add up to.
        totals = printed_claim_totals(
            result,
            self.store.certified_price_adjustment_total(claim["contract_id"], claim["number"]),
        )
        printed_lines = [
            ("items_total", totals["items"]),
            ("materials_on_site", totals["materials"]),
            ("price_adjustment_total", totals["price"]),
        ]
        if totals["rounding"][0]:
            printed_lines.append(("previous_rounding_difference", totals["rounding"]))
        printed_lines.append(("gross_total", totals["gross"]))
        for key, values in printed_lines:
            writer.writerow([key, "", "", "", "", "", values[0], "", values[1], "", values[2]])
        writer.writerow([])
        writer.writerow(["summary"])
        # A snapshot from before the materials line existed carries
        # no materials keys; its materials position is zero, printed
        # as zero rather than left blank.
        summary.setdefault("price_adjustment_prev", totals["price"][0])
        summary.setdefault("price_adjustment_cum", totals["price"][2])
        summary.setdefault("previous_rounding_difference", totals["rounding"][0])
        summary.setdefault("materials_prev", ZERO)
        summary.setdefault("materials_on_site_cum", ZERO)
        summary.setdefault(
            "materials_current",
            Decimal(summary["materials_on_site_cum"]) - Decimal(summary["materials_prev"]),
        )
        for key in (
            "gross_prev",
            "gross_before_adjustment",
            "price_adjustment",
            "price_adjustment_prev",
            "price_adjustment_cum",
            "previous_rounding_difference",
            "price_pc",
            "materials_prev",
            "materials_current",
            "materials_on_site_cum",
            "gross_current",
            "gross_cum",
            "retention_withheld",
            "retention_released",
            "retention_held_cum",
            "advance_total",
            "advance_recovery",
            "advance_recovered_cum",
            "advance_balance",
            "advance_scheduled_later",
            "delay_days_cumulative",
            "ld_rate_per_day",
            "ld_this",
            "ld_deducted_cum",
            "early_days_cumulative",
            "acceleration_days_paid",
            "bonus_eligible_days",
            "bonus_rate_per_day",
            "bonus_cap",
            "bonus_this",
            "bonus_paid_cum",
            "other_deductions",
            "withholding_withheld",
            "withholding_released",
            "withholding_held_cum",
            "net_current",
            "net_paid_cum",
        ):
            writer.writerow([key, summary.get(key, "")])
            if key == "net_current" and Decimal(summary[key]) < 0:
                writer.writerow(["overpaid_amount_owed_back", -Decimal(summary[key])])
        # net_paid_cum is the cumulative certified net, not money paid:
        # name it correctly and put actually paid / remaining beside it.
        paid = paid_actually(self.store, claim["contract_id"], claim["number"])
        writer.writerow(["net_certified_cum", summary["net_paid_cum"]])
        writer.writerow(["paid_actually", paid])
        writer.writerow(["remaining", Decimal(summary["net_paid_cum"]) - paid])
        qty_value = ZERO
        if meta.get("certified"):
            rates = {line["code"]: Decimal(line["rate"]) for line in result["lines"]}
            claimed_lines = (
                {line["code"]: self._line_with_prev_parts(claim, line) for line in claimed_snapshot["lines"]}
                if claimed_snapshot
                else {}
            )
            qty_value = qty_deduction_value(meta.get("deductions", []), claimed_lines, rates, contract["rounding_rule"])
        writer.writerow(["qty_deduction_value_already_removed", qty_value])
        writer.writerow([])
        held_opening = summary["retention_held_cum"] - summary["retention_withheld"] + summary["retention_released"]
        writer.writerow(
            ["retention_statement", "opening_held", "withheld_this_claim", "released_this_claim", "closing_held"]
        )
        writer.writerow(
            [
                "retention",
                held_opening,
                summary["retention_withheld"],
                summary["retention_released"],
                summary["retention_held_cum"],
            ]
        )
        writer.writerow(
            [
                "advance_statement",
                "advance_paid",
                "opening_recovered",
                "recovered_this_claim",
                "cumulative_recovered",
                "balance",
                "advance_scheduled_later",
            ]
        )
        writer.writerow(
            [
                "advance",
                summary["advance_total"],
                summary["advance_recovered_cum"] - summary["advance_recovery"],
                summary["advance_recovery"],
                summary["advance_recovered_cum"],
                summary["advance_balance"],
                summary.get("advance_scheduled_later", ""),
            ]
        )
        writer.writerow(["damages_statement", "opening_deducted", "this_claim", "cumulative_deducted", "cap"])
        writer.writerow(
            [
                "damages",
                summary["ld_deducted_cum"] - summary["ld_this"],
                summary["ld_this"],
                summary["ld_deducted_cum"],
                summary["ld_cap"],
            ]
        )
        writer.writerow(
            [
                "bonus_statement",
                "opening_paid",
                "this_claim",
                "cumulative_paid",
                "cap",
                "early_days",
                "acceleration_days_paid",
                "eligible_days",
            ]
        )
        writer.writerow(
            [
                "bonus",
                Decimal(summary.get("bonus_paid_cum") or ZERO) - Decimal(summary.get("bonus_this") or ZERO),
                summary.get("bonus_this", ""),
                summary.get("bonus_paid_cum", ""),
                summary.get("bonus_cap", ""),
                summary.get("early_days_cumulative", ""),
                summary.get("acceleration_days_paid", ""),
                summary.get("bonus_eligible_days", ""),
            ]
        )
        withholding_withheld = Decimal(summary.get("withholding_withheld") or ZERO)
        withholding_released = Decimal(summary.get("withholding_released") or ZERO)
        withholding_held = Decimal(summary.get("withholding_held_cum") or ZERO)
        writer.writerow(
            [
                "withholding_statement",
                "opening_held",
                "withheld_this_claim",
                "released_this_claim",
                "closing_held",
            ]
        )
        writer.writerow(
            [
                "withholding",
                withholding_held - withholding_withheld + withholding_released,
                withholding_withheld,
                withholding_released,
                withholding_held,
            ]
        )
        writer.writerow([])
        writer.writerow(["variation_orders"])
        writer.writerow(
            ["number", "title", "approval_date", "approval_ref", "value", "executed_this_claim", "executed_to_date"]
        )
        lines_by_code = {line["code"]: line for line in result["lines"]}
        approved_vos = meta.get("variations")
        if approved_vos is None:
            approved_vos = [
                v for v in self.store.list_variations(contract["id"]) if v["approved"] and not v.get("withdrawn")
            ]
        if not approved_vos:
            writer.writerow(["none yet — مفيش أوامر تغيير معتمدة لسه"])
        for vo in approved_vos:
            executed_this = sum(
                (
                    lines_by_code[line["code"]]["current_amount"]
                    for line in vo["lines"]
                    if line["code"] in lines_by_code
                ),
                ZERO,
            )
            executed_to_date = sum(
                (lines_by_code[line["code"]]["cum_amount"] for line in vo["lines"] if line["code"] in lines_by_code),
                ZERO,
            )
            writer.writerow(
                [
                    vo["number"],
                    vo["title"],
                    vo["approval_date"],
                    vo["approval_ref"],
                    vo["value"],
                    executed_this,
                    executed_to_date,
                ]
            )
        writer.writerow([])
        writer.writerow(["deductions"])
        writer.writerow(["item_code", "qty_deducted", "amount_deducted", "reason"])
        deductions = meta.get("deductions")
        if deductions is None:
            deductions = self.store.list_deductions(claim_id)
        if not deductions:
            writer.writerow(["none — مفيش خصومات مسجلة"])
        for deduction in deductions:
            writer.writerow(
                [
                    deduction["item_code"] or "",
                    deduction["qty_deducted"],
                    deduction["amount_deducted"],
                    deduction["reason"],
                ]
            )
        writer.writerow([])
        writer.writerow(["withholdings"])
        writer.writerow(
            [
                "held_from_claim",
                "amount",
                "obligation_kind",
                "obligation",
                "reason",
                "release_condition",
                "status",
                "released_in_claim",
                "release_note",
                "release_date",
            ]
        )
        # A frozen claimed/certified pack prints its frozen lines; a
        # snapshot from before withholding existed has none.  Only a
        # live draft reads today's rows.
        if "withholdings" in meta:
            withholdings = meta["withholdings"]
        elif label == "draft":
            withholdings = self._claim_withholdings(claim)
        else:
            withholdings = []
        if not withholdings:
            writer.writerow(["none — مفيش مبالغ محجوزة"])
        for withholding in withholdings:
            writer.writerow(
                [
                    withholding["claim_number"],
                    withholding["amount"],
                    withholding["obligation_kind"],
                    obligation_label(withholding),
                    withholding["reason"],
                    withholding["release_condition"],
                    withholding["status"],
                    withholding.get("released_claim_number") or "",
                    withholding.get("release_note") or "",
                    withholding.get("release_date") or "",
                ]
            )
        if claimed_snapshot and certified_snapshot:
            writer.writerow([])
            writer.writerow(["claimed_vs_certified"])
            writer.writerow(["claimed_gross_this_claim", claimed_snapshot["summary"]["gross_current"]])
            writer.writerow(["certified_gross_this_claim", certified_snapshot["summary"]["gross_current"]])
            writer.writerow(["claimed_gross_cumulative", claimed_snapshot["summary"]["gross_cum"]])
            writer.writerow(["certified_gross_cumulative", certified_snapshot["summary"]["gross_cum"]])
        if claim["is_final"]:
            writer.writerow([])
            writer.writerow(["retention_release_closing" if claim["is_final"] == 2 else "final_closing"])
            writer.writerow(["cumulative_certified_gross", summary["gross_cum"]])
            writer.writerow(["total_net_certified", summary["net_paid_cum"]])
            writer.writerow(["paid_actually", paid])
            writer.writerow(["remaining", Decimal(summary["net_paid_cum"]) - paid])
            writer.writerow(["retention_still_held", summary["retention_held_cum"]])
            writer.writerow(["withholding_still_held", withholding_held])
            writer.writerow(
                [
                    "total_after_retention_release",
                    summary["net_paid_cum"] + summary["retention_held_cum"] + withholding_held,
                ]
            )
        writer.writerow([])
        writer.writerow(["measurement sheets"])
        writer.writerow(["code", "location", "dimensions", "count", "quantity", "unit", "date", "measured_by", "notes"])
        sheets = meta.get("measurement_sheets")
        if sheets is None:
            sheets = self.store.list_measurement_sheets(claim_id)
        for sheet in sheets:
            writer.writerow(
                [
                    sheet["item_code"],
                    sheet["location"],
                    sheet["dimensions"],
                    sheet["count"],
                    sheet["quantity"],
                    sheet["item_unit"],
                    sheet["measured_on"],
                    sheet["measured_by"],
                    sheet.get("notes") or "",
                ]
            )
        body = ("\ufeff" + out.getvalue()).encode("utf-8")
        return (
            200,
            "text/csv; charset=utf-8",
            body,
            {"Content-Disposition": f"attachment; filename=claim-{claim['number']}-{label}.csv"},
        )

    # -- variation import / amend / withdraw ----------------------------------
