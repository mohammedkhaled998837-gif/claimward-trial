"""Validation checks applied before a claim is created."""

from __future__ import annotations

from decimal import Decimal

from ..domain import advance_due, cumulative_line_amount, defects_period_end, defects_period_label
from ..money import ZERO, Rounding, fmt, pct_of
from ..store_defects import assessed_cost, defect_cost_deduction_reason, is_defect_deduction_line
from .common import PageHost, Row


class ClaimValidationMixin(PageHost):
    def _negative_correction_errors(
        self, contract: Row, quantities: dict[int, Decimal], reason: str, before_number: int | None = None
    ) -> list[str]:
        """A current quantity below the certified previous is a
        correction of certified work (GCC 44.6): it needs its written
        reason on the claim, never a silent negative."""
        if reason:
            return []
        _, per_item = self.store.previous_position(contract["id"], before_number=before_number)
        errors = []
        for item in self.store.list_items(contract["id"]):
            prev_qty = per_item.get(item["code"], {}).get("cum_qty", ZERO)
            cum_qty = quantities.get(item["id"])
            if cum_qty is not None and cum_qty < prev_qty:
                errors.append(
                    f"Item {item['code']} "
                    f"cumulative quantity drops below the certified "
                    f"previous; a written correction reason is required. "
                    f"Nothing was saved."
                )
        return errors

    def _sequence_errors(self, claim: Row) -> list[str]:
        """Claims submit/certify in number order, previous = certified.

        Certifying out of order pays the same work twice while the
        cumulative position still reads once (review B1).
        """
        errors = []
        all_claims = self.store.list_claims(claim["contract_id"])
        certified_numbers = {c["number"] for c in all_claims if c["status"] == "certified"}
        for other in all_claims:
            if (
                other["number"] < claim["number"]
                and other["status"] in ("draft", "submitted", "returned")
                and other["number"] not in certified_numbers
            ):
                errors.append(
                    f"Claim {other['number']} is not "
                    f"certified yet; claims are submitted and certified "
                    f"in order so the same work is never paid twice. "
                    f"Nothing was saved."
                )
        return errors

    def _kind_errors(
        self,
        contract: Row,
        is_final_value: object,
        period_from: str,
        exclude_claim_id: int | None = None,
        supersedes_id: int | None = None,
        require_defect_deductions: bool = False,
    ) -> list[str]:
        """Final / retention-release sequence discipline.

        A corrected version stands in place of the claim it supersedes,
        so that original is not counted against it: the corrected final
        claim is not a second final claim, and the corrected retention
        release is not a second release.
        """
        kind = 2 if is_final_value in ("retention_release", 2) else 1 if is_final_value in (True, 1, "yes") else 0
        others = [
            c
            for c in self.store.list_claims(contract["id"])
            if c["id"] not in (exclude_claim_id, supersedes_id) and c["status"] not in ("superseded", "returned")
        ]
        errors = []
        finals = [c for c in others if c["is_final"] == 1]
        releases = [c for c in others if c["is_final"] == 2]
        if kind == 0 and finals:
            errors.append("A final claim already exists; no interim claim follows it.")
        if kind == 1 and finals:
            errors.append("A final claim already exists; supersede it to correct it.")
        if kind == 2:
            if releases:
                errors.append("The remaining retention is released once.")
            certified_finals = [c for c in finals if c["status"] == "certified"]
            if not certified_finals:
                errors.append("Retention release follows a certified final claim; none exists yet.")
            else:
                final = certified_finals[-1]
                cert_date = final.get("completion_certificate_date") or ""
                ready_date = defects_period_end(contract, cert_date)
                if ready_date is None:
                    errors.append("completion certificate date and defects period must be recorded first.")
                elif period_from:
                    ready = ready_date.isoformat()
                    if period_from <= ready:
                        errors.append(
                            f"Defects liability period ends "
                            f"{ready} ({defects_period_label(contract)} "
                            f"from the completion certificate "
                            f"{cert_date}); retention release is after "
                            f"that date."
                        )
            # GCC 50.2 second half also needs every notified defect
            # PM-certified corrected; GCC 38 extends the period while
            # one stands, so passing the date alone never releases.
            # The one other way through is GCC 39.1: a PM-assessed
            # uncorrected-defect cost carried as a named deduction
            # line on this claim, checked at submit/certify.
            for defect in self.store.open_defect_notices(contract["id"]):
                cost = assessed_cost(defect)
                if cost is None:
                    errors.append(
                        f"Defect "
                        f"notice {defect['number']} notified "
                        f"{defect['notice_date']} with repair deadline "
                        f"{defect['repair_deadline']} is still "
                        f"unrepaired and not PM-certified corrected; "
                        f"the defects period is extended and the "
                        f"second retention half stays blocked even "
                        f"after the period date. Nothing was saved."
                    )
                elif require_defect_deductions and exclude_claim_id is not None:
                    reason = defect_cost_deduction_reason(defect)
                    lines = self.store.list_deductions(exclude_claim_id)
                    if not any(
                        Decimal(line["amount_deducted"]) == cost
                        and not Decimal(line["qty_deducted"])
                        and line["reason"] == reason
                        for line in lines
                    ):
                        errors.append(
                            f"The "
                            f"assessed uncorrected-defect cost for "
                            f"{defect['number']} ({fmt(cost)} {contract['currency']}) must be a "
                            f"named deduction line on this claim before "
                            f"it moves; nothing was saved."
                        )
            if require_defect_deductions and exclude_claim_id is not None:
                # A defect-cost line from an earlier assessment (or a
                # defect since certified/cleared) must never ride on
                # top of the current one: that deducts the same defect
                # twice. The draft sync below replaces such lines;
                # on a submitted claim this blocks by name until it
                # is returned to draft and resubmitted.
                expected = {
                    (assessed_cost(d), defect_cost_deduction_reason(d))
                    for d in self.store.open_defect_notices(contract["id"])
                    if assessed_cost(d) is not None
                }
                notices = self.store.list_defect_notices(contract["id"])
                seen: set[tuple[Decimal | None, str]] = set()
                for line in self.store.list_deductions(exclude_claim_id):
                    if not any(is_defect_deduction_line(line["reason"], d) for d in notices):
                        continue
                    key = (Decimal(line["amount_deducted"]), line["reason"])
                    if key not in expected or key in seen:
                        errors.append(
                            "A stale or duplicate defect-cost "
                            f"deduction line ({fmt(Decimal(line['amount_deducted']))} "
                            f"{contract['currency']}: {line['reason']}) "
                            "does not match the current "
                            "assessment; return the claim to draft and "
                            "resubmit so the line is replaced, never "
                            "deducted twice. Nothing was saved."
                        )
                    seen.add(key)
        return errors

    def _ensure_defect_deduction_lines(self, claim: Row) -> None:
        """Put each assessed uncorrected-defect cost on a retention-
        release draft as its named deduction line (GCC 39.1), so a
        draft converted to a release claim is not a dead end at
        submit. Deleting the line afterwards still blocks certify."""
        if claim["is_final"] != 2:
            return
        # Sync, never stack: a line from an earlier assessment of the
        # same notice (or a defect since certified/withdrawn/cleared)
        # is replaced by the current assessment, so one defect is
        # deducted exactly once at its current assessed cost.
        expected = {
            (assessed_cost(d), defect_cost_deduction_reason(d))
            for d in self.store.open_defect_notices(claim["contract_id"])
            if assessed_cost(d) is not None
        }
        notices = self.store.list_defect_notices(claim["contract_id"])
        kept: set[tuple[Decimal | None, str]] = set()
        for line in self.store.list_deductions(claim["id"]):
            if not any(is_defect_deduction_line(line["reason"], d) for d in notices):
                continue
            key = (Decimal(line["amount_deducted"]), line["reason"])
            if key in expected and key not in kept:
                kept.add(key)
            else:
                self.store.delete_deduction(line["id"])
        for cost, reason in expected:
            if (cost, reason) not in kept and cost is not None:
                self.store.add_deduction(claim["id"], None, ZERO, cost, reason)

    def _manual_amount_errors(
        self,
        contract: Row,
        retention_release: Decimal,
        advance_recovery: Decimal,
        is_final_value: object,
        quantities: dict[int, Decimal] | None = None,
        before_number: int | None = None,
        period_to: str | None = None,
    ) -> list[str]:
        """Manual release/recovery only in manual mode, release capped."""
        errors = []
        kind = 2 if is_final_value in ("retention_release", 2) else 1 if is_final_value in (True, 1, "yes") else 0
        mode = contract["retention_release_mode"]
        if retention_release and (mode != "manual" or kind == 2):
            errors.append("Manual retention release applies only when the contract's release mode is manual; enter 0.")
        elif retention_release:
            previous, per_item = self.store.previous_position(contract["id"], before_number=before_number)
            rnd = Rounding(contract["rounding_rule"])
            gross_current = ZERO
            quantities = quantities or {}
            for item in self.store.list_items(contract["id"]):
                prev = per_item.get(item["code"], {})
                prev_qty = prev.get("cum_qty", ZERO)
                cum_qty = quantities.get(item["id"], prev_qty)
                line = {
                    "code": item["code"],
                    "rate": Decimal(item["rate"]),
                    "prev_cum_qty": prev_qty,
                    "cum_qty": cum_qty,
                    **self._rate_part_fields(contract["id"], item, prev),
                }
                gross_current += cumulative_line_amount(rnd, line) - Decimal(prev.get("cum_amount", ZERO))
            withheld = rnd.money(pct_of(contract["retention_pct"], gross_current))
            held_available = previous["retention_held_cum"] + withheld
            if retention_release > held_available:
                errors.append(
                    f"Retention release exceeds the amount actually held ({fmt(held_available)}); nothing was saved."
                )
        if advance_recovery and contract["advance_recovery_method"] != "manual":
            errors.append(
                "Manual advance recovery applies only when the contract's recovery method is manual; enter 0."
            )
        elif advance_recovery:
            previous, _ = self.store.previous_position(contract["id"], before_number=before_number)
            rnd = Rounding(contract["rounding_rule"])
            balance = rnd.money(advance_due(contract, period_to)[0]) - previous["advance_recovered_cum"]
            if advance_recovery > balance:
                errors.append(
                    f"Manual advance recovery exceeds the outstanding balance ({fmt(balance)}); nothing was saved."
                )
        return errors

    def _missing_quantity_codes(self, claim: Row) -> list[str]:
        quantities = self.store.claim_quantities(claim["id"])
        return [item["code"] for item in self.store.list_items(claim["contract_id"]) if item["id"] not in quantities]
