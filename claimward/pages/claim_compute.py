"""Claim computation, snapshots, payment due, and variation summary."""

from __future__ import annotations

import json
from datetime import date, timedelta
from decimal import Decimal
from typing import Any, cast

from ..domain import compute_claim, cumulative_line_amount, debt_layers, from_jsonable
from ..money import ROUNDING_RULES, ZERO, Rounding, fmt
from .common import PageHost, Row, _deduction_snapshot, _rerate_rule_text, _sheet_snapshot, _withholding_snapshot, esc


class ClaimComputeMixin(PageHost):
    def _claim_withholdings(self, claim: Row) -> list[Row]:
        """Withholding lines this claim number holds or releases."""
        return [
            w
            for w in self.store.list_withholdings(claim["contract_id"])
            if w["claim_number"] == claim["number"] or w.get("released_claim_number") == claim["number"]
        ]

    def _bonus_days(self, contract: Row, claim: Row) -> tuple[Decimal, Decimal | None]:
        early = ZERO
        intended_raw = (
            self.store.revised_completion_date(contract["id"])
            if contract.get("id")
            else contract.get("completion_date") or ""
        )
        cert_raw = claim.get("completion_certificate_date") or ""
        if intended_raw and cert_raw:
            early = Decimal(max(0, (date.fromisoformat(intended_raw) - date.fromisoformat(cert_raw)).days))
        raw_acceleration = claim.get("acceleration_days_paid")
        acceleration = Decimal(raw_acceleration) if raw_acceleration not in (None, "") else None
        return early, acceleration

    def _rate_part_fields(self, contract_id: int, item: Row, prev: Row) -> Row:
        """Rate-part inputs for one claim line.

        Quantities certified before a rate change stay at their
        certified rate unless the approved VO decision explicitly
        includes them (then the difference is a named line in the
        next claim, labelled with the VO).
        """
        prev_parts = prev.get("rate_parts") or []
        decision = None
        if prev_parts and Decimal(item["rate"]) != prev_parts[-1]["rate"]:
            decision = self.store.rate_change_decision(
                contract_id, item["code"], prev_parts[-1]["rate"], Decimal(item["rate"])
            )
        return {
            "prev_rate_parts": prev_parts,
            "rate_change_includes_certified": bool(decision and decision["includes_certified"]),
            "rate_change_label": decision["label"] if decision else "",
        }

    def _line_with_prev_parts(self, claim: Row, line: Row) -> Row:
        """A claimed line carrying its certified rate parts.

        A claim submitted before rate parts were recorded has none in
        its frozen snapshot; without them its cumulative amount (and
        any quantity deduction against it) would price the whole
        quantity at the last rate.  The certified parts are rebuilt
        from the approved chain, so the deduction value is the same
        cumulative movement the certified claim will show.
        """
        if line.get("rate_parts") or line.get("prev_rate_parts"):
            return line
        _, per_item = self.store.previous_position(claim["contract_id"], before_number=claim["number"])
        prev = per_item.get(line["code"], {})
        if not prev.get("rate_parts"):
            return line
        return {**line, "prev_rate_parts": prev["rate_parts"]}

    def compute_for_claim(self, claim: Row, certified: bool = False) -> tuple[Row, Row]:
        if certified:
            claimed = self._snapshot(claim, "claimed")
            if claimed is not None:
                return self._compute_certified_from_claimed(claim, claimed)
        contract = self.store.get_contract(claim["contract_id"])
        # Case 12: a corrected version of an old claim is calculated
        # under that claim's own frozen terms (contract settings and
        # line rates in its certified snapshot), never today's
        # settings or price list.  An explicit VO decision that
        # includes certified quantities still reprices, named.
        terms = contract
        original_lines: dict[str, Row] = {}
        original_meta: Row = {}
        parent_id = claim.get("supersedes_id") or claim.get("rework_of_id")
        if parent_id:
            parent = self.store.get_claim(parent_id)
            if parent:
                snap = self._snapshot(parent, "certified") or self._snapshot(parent, "claimed")
                if snap:
                    original_meta = snap.get("meta") or {}
                    terms = original_meta.get("contract_snapshot") or contract
                    original_lines = {line["code"]: line for line in snap.get("lines") or []}
        previous, per_item = self.store.previous_position(claim["contract_id"], before_number=claim["number"])
        quantities = self.store.claim_quantities(claim["id"])
        deductions = self.store.list_deductions(claim["id"])
        qty_deducted: dict[Any, Any] = {}
        amount_deducted = ZERO
        if certified:
            for deduction in deductions:
                # A deduction stated as quantity AND its amount is one
                # deduction (the amount values the quantity); only an
                # amount with no quantity is deducted again as money.
                if not Decimal(deduction["qty_deducted"]):
                    amount_deducted += Decimal(deduction["amount_deducted"])
                if deduction["item_id"]:
                    qty_deducted[deduction["item_id"]] = qty_deducted.get(deduction["item_id"], ZERO) + Decimal(
                        deduction["qty_deducted"]
                    )
        lines = []
        for item in self.store.list_items(claim["contract_id"]):
            prev = per_item.get(item["code"], {})
            prev_qty = prev.get("cum_qty", ZERO)
            cum_qty = quantities.get(item["id"], prev_qty)
            if certified:
                cum_qty = cum_qty - qty_deducted.get(item["id"], ZERO)
            original_line = original_lines.get(item["code"])
            rate = Decimal(item["rate"])
            boq_qty = Decimal(item["boq_qty"])
            if original_line is not None:
                decision = None
                if Decimal(original_line["rate"]) != rate:
                    decision = self.store.rate_change_decision(
                        claim["contract_id"], item["code"], Decimal(original_line["rate"]), rate
                    )
                if not (decision and decision["includes_certified"]):
                    rate = Decimal(original_line["rate"])
                boq_qty = Decimal(original_line["boq_qty"])
            lines.append(
                {
                    "item_id": item["id"],
                    "code": item["code"],
                    "description": item["description"],
                    "unit": item["unit"],
                    "rate": rate,
                    "boq_qty": boq_qty,
                    "prev_cum_qty": prev_qty,
                    "prev_amount": prev.get("cum_amount", ZERO),
                    "cum_qty": cum_qty,
                    **self._rate_part_fields(claim["contract_id"], item, prev),
                }
            )
        early_days, acceleration_days = self._bonus_days(
            {**terms, "id": None} if terms is not contract else contract, claim
        )
        result = compute_claim(
            terms,
            lines,
            previous,
            delay_days_cumulative=Decimal(claim["delay_days_cumulative"]),
            early_days_cumulative=early_days,
            acceleration_days_paid=acceleration_days,
            is_final=("retention_release" if claim["is_final"] == 2 else bool(claim["is_final"])),
            retention_release_manual=Decimal(claim["retention_release_manual"]),
            advance_recovery_manual=Decimal(claim["advance_recovery_manual"]),
            price_adjustment_manual=Decimal(claim.get("price_adjustment_manual") or ZERO),
            other_deductions=amount_deducted,
            withholding_withheld=(
                self.store.withholding_totals(claim["contract_id"], claim["number"])[0] if certified else ZERO
            ),
            withholding_released=(
                self.store.withholding_totals(claim["contract_id"], claim["number"])[1] if certified else ZERO
            ),
            claim_index=claim["number"],
            revised_contract_value=(
                Decimal(original_meta["revised_contract_value"])
                if original_meta.get("revised_contract_value")
                else self.store.revised_contract_value(contract)
            ),
            period_to=claim["period_to"],
            materials_on_site_cum=self.store.materials_totals(claim["contract_id"], as_of=claim["period_to"])[
                "claim_cum"
            ],
        )
        result["meta"] = {
            "contract_name": contract["name"],
            "project": contract["project"],
            "owner": contract["owner"],
            "consultant": claim.get("consultant_name") or contract["consultant"],
            "prepared_by": claim.get("prepared_by", ""),
            "consultant_name": claim.get("consultant_name", ""),
            "correction_reason": claim.get("correction_reason", ""),
            "submitted_date": claim.get("submitted_date", ""),
            "currency": contract["currency"],
            "country": contract.get("country", ""),
            "rule_set": contract["rule_set"],
            "rounding_rule": contract["rounding_rule"],
            "rounding_label": ROUNDING_RULES[contract["rounding_rule"]],
            "claim_number": claim["number"],
            "period_from": claim["period_from"],
            "period_to": claim["period_to"],
            "is_final": claim["is_final"] == 1,
            "certified": certified,
            "completion_date": contract.get("completion_date", ""),
            "completion_certificate_date": claim.get("completion_certificate_date", ""),
            "delay_days_reason": claim.get("delay_days_reason", ""),
            "delay_days_previous_cumulative": str(
                self._previous_delay(
                    claim["contract_id"], before_number=claim["number"], supersedes_id=claim.get("supersedes_id")
                )[0]
            ),
            "defects_liability_months": contract.get("defects_liability_months"),
            "defects_liability_days": contract.get("defects_liability_days"),
            "payment_due_days": contract.get("payment_due_days"),
            "rerate_rule": _rerate_rule_text(terms),
            "retention_release_mode": terms["retention_release_mode"],
            "advance_kind": terms["advance_kind"],
            "advance_value": terms.get("advance_value"),
            "advance_recovery_method": terms["advance_recovery_method"],
            "advance_recovery_value": terms.get("advance_recovery_value"),
            "original_contract_amount": contract["contract_amount"],
            "revised_contract_value": str(
                Decimal(original_meta["revised_contract_value"])
                if original_meta.get("revised_contract_value")
                else self.store.revised_contract_value(contract)
            ),
            "deductions": _deduction_snapshot(deductions),
            "withholdings": _withholding_snapshot(self._claim_withholdings(claim)),
            # Frozen as-at-this-version state: reprints and CSVs print
            # from here, never from today's settings or later VOs.
            "contract_snapshot": {k: v for k, v in terms.items() if k not in ("next_claim_number",)},
            "variations": self._variation_snapshot(contract),
            "measurement_sheets": _sheet_snapshot(self.store.list_measurement_sheets(claim["id"])),
            "retention_pct": terms["retention_pct"],
            "ld_rate_kind": terms["ld_rate_kind"],
            "ld_rate_value": terms.get("ld_rate_value"),
            "ld_cap_kind": terms["ld_cap_kind"],
            "ld_cap_value": terms.get("ld_cap_value"),
            "ld_cap_basis": terms["ld_cap_basis"],
            "bonus_rate_kind": terms.get("bonus_rate_kind"),
            "bonus_rate_value": terms.get("bonus_rate_value"),
            "bonus_cap_kind": terms.get("bonus_cap_kind"),
            "bonus_cap_value": terms.get("bonus_cap_value"),
            "bonus_cap_basis": terms.get("bonus_cap_basis"),
            "acceleration_days_paid": claim.get("acceleration_days_paid"),
            "rerate_mode": terms.get("rerate_mode"),
            "rerate_qty_threshold_pct": terms.get("rerate_qty_threshold_pct"),
            "rerate_value_threshold_pct": terms.get("rerate_value_threshold_pct"),
        }
        if claim["is_final"]:
            result["meta"]["project_deductions"] = self._project_deductions(contract, result, claim["number"])
        return contract, result

    def _compute_certified_from_claimed(self, claim: Row, claimed: Row) -> tuple[Row, Row]:
        """Certify the frozen submitted claim, applying only deductions.

        Settings corrected or a VO approved after submission must not
        reprice the claim: the claimed-vs-certified difference is
        exactly the recorded consultant deductions (review B2).
        """
        meta = dict(claimed.get("meta", {}))
        contract = meta.get("contract_snapshot") or self.store.get_contract(claim["contract_id"])
        deductions = self.store.list_deductions(claim["id"])
        rnd = Rounding(contract["rounding_rule"])
        lines_by_code = {line["code"]: dict(self._line_with_prev_parts(claim, line)) for line in claimed["lines"]}
        amount_deducted = ZERO
        for deduction in deductions:
            qty = Decimal(deduction["qty_deducted"])
            amount = Decimal(deduction["amount_deducted"])
            if qty:
                code = deduction["item_code"]
                if not code or code not in lines_by_code:
                    raise ValueError(
                        f"quantity deduction {qty} names no item "
                        f"in the submitted claim; correct the deduction "
                        f"before certifying"
                    )
                line = lines_by_code[code]
                # The deduction's value is the cumulative-amount
                # movement it causes, not qty x rate rounded alone:
                # cumulative rounding can differ by a piastre.
                before = cumulative_line_amount(rnd, line)
                after = cumulative_line_amount(rnd, line, Decimal(line["cum_qty"]) - qty)
                expected = before - after
                if amount and amount != expected:
                    raise ValueError(
                        f"item {code} deduction: quantity {qty} lowers the "
                        f"cumulative value from {fmt(before)} to {fmt(after)} = "
                        f"{fmt(expected)}, not {fmt(amount)} — quantity and amount "
                        f"deduction do not reconcile; correct it before "
                        f"certifying"
                    )
                line["cum_qty"] = Decimal(line["cum_qty"]) - qty
            else:
                amount_deducted += amount
        summary = claimed["summary"]
        previous = {
            "gross_cum": Decimal(summary["gross_prev"]),
            "retention_held_cum": (
                Decimal(summary["retention_held_cum"])
                - Decimal(summary["retention_withheld"])
                + Decimal(summary["retention_released"])
            ),
            "retention_released_cum": (
                Decimal(summary["retention_released_cum"]) - Decimal(summary["retention_released"])
            ),
            "advance_recovered_cum": (Decimal(summary["advance_recovered_cum"]) - Decimal(summary["advance_recovery"])),
            "ld_deducted_cum": (Decimal(summary["ld_deducted_cum"]) - Decimal(summary["ld_this"])),
            "bonus_paid_cum": (
                Decimal(summary.get("bonus_paid_cum") or ZERO) - Decimal(summary.get("bonus_this") or ZERO)
            ),
            # The claimed position holds/releases nothing itself, so
            # its held balance is the previous certified balance.
            "withholding_held_cum": Decimal(summary.get("withholding_held_cum") or ZERO),
            "net_paid_cum": (Decimal(summary["net_paid_cum"]) - Decimal(summary["net_current"])),
            "materials_on_site_cum": (
                Decimal(summary.get("materials_on_site_cum") or ZERO)
                - Decimal(summary.get("materials_current") or ZERO)
            ),
            # Previous price adjustment is the claimed cumulative
            # minus this claim's adjustment; an old snapshot without
            # the cumulative key falls back to its recorded previous
            # figure, never to a guessed residual.
            "price_adjustment_cum": (
                Decimal(summary["price_adjustment_cum"]) - Decimal(summary.get("price_adjustment") or ZERO)
                if summary.get("price_adjustment_cum") is not None
                else Decimal(summary.get("price_adjustment_prev") or ZERO)
            ),
        }
        withheld_now, released_now = self.store.withholding_totals(claim["contract_id"], claim["number"])
        early_days, acceleration_days = self._bonus_days(contract, claim)
        result = compute_claim(
            contract,
            list(lines_by_code.values()),
            previous,
            delay_days_cumulative=Decimal(claim["delay_days_cumulative"]),
            early_days_cumulative=early_days,
            acceleration_days_paid=acceleration_days,
            is_final=("retention_release" if claim["is_final"] == 2 else bool(claim["is_final"])),
            retention_release_manual=Decimal(claim["retention_release_manual"]),
            advance_recovery_manual=Decimal(claim["advance_recovery_manual"]),
            price_adjustment_manual=Decimal(claim.get("price_adjustment_manual") or ZERO),
            other_deductions=amount_deducted,
            withholding_withheld=withheld_now,
            withholding_released=released_now,
            claim_index=claim["number"],
            revised_contract_value=Decimal(meta.get("revised_contract_value") or contract["contract_amount"]),
            period_to=claim["period_to"],
            materials_on_site_cum=Decimal(summary.get("materials_on_site_cum") or ZERO),
        )
        meta["certified"] = True
        meta["deductions"] = _deduction_snapshot(deductions)
        meta["withholdings"] = _withholding_snapshot(self._claim_withholdings(claim))
        meta["measurement_sheets"] = _sheet_snapshot(self.store.list_measurement_sheets(claim["id"]))
        result["meta"] = meta
        if claim["is_final"]:
            result["meta"]["project_deductions"] = self._project_deductions(contract, result, claim["number"])
        return contract, result

    def _snapshot(self, claim: Row, kind: str) -> Row | None:
        raw = claim["certified_snapshot_json"] if kind == "certified" else claim["snapshot_json"]
        if not raw:
            return None
        return cast(Row, from_jsonable(json.loads(raw)))

    def _payment_due(self, contract: Row, claim: Row) -> str:
        """Payment due date from the contract's own entered setting."""
        if not claim.get("certificate_date"):
            return ""
        from datetime import datetime

        try:
            certified = datetime.fromisoformat(claim["certificate_date"]).date()
        except ValueError:
            return ""
        # One frozen rule everywhere: due days from the oldest
        # certified version's snapshot, as interest, portfolio and
        # aging read them; today's setting never moves this date.
        days = self.store.frozen_payment_due_days(claim, contract)
        if days is None:
            return (
                "<p>Payment due days not recorded in the contract "
                "settings; correct the settings — the program will "
                "not guess them.</p>"
            )
        # Same layer rule as interest, portfolio and aging: due
        # from the first certificate in the chain, so a correction
        # never resets the age of certified money.
        layers = debt_layers(self.store.certified_chain(claim), days)
        due = layers[0][1] if layers else certified + timedelta(days=days)
        rule_set = contract["rule_set"]
        reference = ""
        if rule_set.startswith("World Bank"):
            reference = " (GCC 45.1 in the named contract system)"
        elif rule_set.startswith("FAR"):
            reference = " (FAR 52.232-27 in the named contract system)"
        return (
            f"<p>Payment due date: {due.isoformat()} — "
            f"payment due {days} days after the first certificate "
            "in the chain per the "
            f"contract setting{reference}.</p>"
        )

    def _variation_summary(self, contract: Row, result: Row | None = None) -> str:
        meta = (result or {}).get("meta", {})
        if "variations" in meta:
            variations = meta["variations"]
        else:
            variations = [
                v for v in self.store.list_variations(contract["id"]) if v["approved"] and not v.get("withdrawn")
            ]
        if not variations:
            return """
<h2>Approved variation orders</h2>
<p>no approved variation orders yet.</p>"""
        lines_by_code = {}
        if result:
            lines_by_code = {line["code"]: line for line in result["lines"]}
        rows = []
        for v in variations:
            executed_this = ZERO
            executed_to_date = ZERO
            for vo_line in v["lines"]:
                line = lines_by_code.get(vo_line["code"])
                if line:
                    executed_this += line["current_amount"]
                    executed_to_date += line["cum_amount"]
            rows.append(
                f"<tr><td>{esc(v['number'])}</td><td>{esc(v['title'])}</td>"
                f"<td>{esc(v['approval_date'])}</td>"
                f"<td>{esc(v['approval_ref'])}</td>"
                f"<td class='num'>{fmt(v['value'])}</td>"
                f"<td class='num'>{fmt(executed_this)}</td>"
                f"<td class='num'>{fmt(executed_to_date)}</td></tr>"
            )
        return f"""
<h2>Approved variation orders</h2>
<table><tr><th>Number</th><th>Title</th><th>Approval date</th>
<th>Approval reference</th><th>Value</th><th>Executed this claim</th>
<th>Executed to date</th></tr>{"".join(rows)}</table>
<p>Original contract value:
<span class='num'>{fmt(contract["contract_amount"])}</span> |
Approved variation orders:
<span class='num'>{fmt(Decimal(meta.get("revised_contract_value") or self.store.revised_contract_value(contract)) - Decimal(contract["contract_amount"]))}</span> |
Contract value after approved variation orders:
<span class='num'>{fmt(meta.get("revised_contract_value") or self.store.revised_contract_value(contract))}</span>
{esc(contract["currency"])}</p>"""
