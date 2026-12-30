"""Claim creation and its variation/deduction snapshots."""

from __future__ import annotations

from typing import Any

from .. import importing
from ..domain import stale_price_index_errors
from ..money import ZERO
from ..store_contracts import name_too_long
from ..store_defects import assessed_cost, defect_cost_deduction_reason
from .common import Form, PageHost, Response, Row, _first, error_page, redirect


class ClaimCreationMixin(PageHost):
    def create_claim(self, contract_id: int, form: Form) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["العقد غير موجود"], status=404)
        errors = []
        if contract.get("archived"):
            errors.append(
                "العقد مؤرشف — contract is archived"
                f" ({contract.get('archive_reason') or ''}); unarchive "
                "it from the contract page first. Nothing was saved."
            )
        period = {}
        for name, label in (("period_from", "من تاريخ"), ("period_to", "إلى تاريخ")):
            try:
                period[name] = importing.parse_date(_first(form, name), label)
            except ValueError as exc:
                errors.append(str(exc))
        if len(period) == 2 and period["period_from"] > period["period_to"]:
            errors.append("تاريخ البداية بعد تاريخ النهاية — period is reversed")
        quantities, qty_errors = self._parse_quantities(contract, form)
        errors += qty_errors
        if len(period) == 2:
            for existing in self.store.list_claims(contract_id):
                if existing["status"] == "superseded":
                    continue
                if period["period_from"] <= existing["period_to"] and period["period_to"] >= existing["period_from"]:
                    errors.append(
                        f"فترة المستخلص بتتداخل مع مستخلص "
                        f"{existing['number']} ({existing['period_from']} "
                        f"← {existing['period_to']}) — الفترات ما "
                        f"تتداخلش عشان نفس الشغل ما يتدفعش مرتين. "
                        f"فيه مستخلص لنفس الفترة أصلًا — period overlaps claim {existing['number']}; "
                        f"correct that claim instead. Nothing was saved."
                    )
                elif period["period_to"] < existing["period_from"]:
                    errors.append(
                        f"فترة المستخلص قبل مستخلص {existing['number']} "
                        f"({existing['period_from']} ← "
                        f"{existing['period_to']}) — المستخلصات "
                        f"بفترات متتابعة بالترتيب. Claim periods run "
                        f"in order; this period precedes claim "
                        f"{existing['number']}. Nothing was saved."
                    )
        scalars, scalar_errors = self._parse_claim_scalars(
            form, contract, previous_delay=self._previous_delay(contract_id)
        )
        errors += scalar_errors
        if len(period) == 2:
            errors += stale_price_index_errors(contract, period["period_from"], period["period_to"])
        # The form shows the contract's current names prefilled and
        # editable; what is entered (or shown) freezes on this claim.
        prepared_by = _first(form, "prepared_by").strip() or (contract.get("engineer") or "")
        consultant_name = _first(form, "consultant_name").strip() or contract["consultant"]
        correction_reason = _first(form, "correction_reason").strip()
        # Signatory names past the name limit, both
        # named at once with the other form errors.
        for label, value in (("prepared_by", prepared_by), ("consultant_name", consultant_name)):
            too_long = name_too_long(label, value)
            if too_long:
                errors.append(too_long)
        errors += self._negative_correction_errors(contract, quantities, correction_reason)
        if len(period) == 2 and not scalar_errors:
            errors += self._kind_errors(contract, scalars["is_final"], period["period_from"])
            errors += self._manual_amount_errors(
                contract,
                scalars["retention_release"],
                scalars["advance_recovery"],
                scalars["is_final"],
                quantities=quantities,
                period_to=period["period_to"],
            )
        if errors:
            return error_page(errors, f"/contracts/{contract_id}/claims/new")
        claim_id = self.store.create_claim(
            contract_id,
            period["period_from"],
            period["period_to"],
            2 if scalars["is_final"] == "retention_release" else scalars["is_final"],
            scalars["delay_days"],
            scalars["retention_release"],
            scalars["advance_recovery"],
            quantities,
            completion_certificate_date=scalars["completion_certificate_date"],
            delay_days_reason=scalars["delay_days_reason"],
            prepared_by=prepared_by,
            consultant_name=consultant_name,
            correction_reason=correction_reason,
            price_adjustment_manual=scalars["price_adjustment_manual"],
            price_adjustment_reason=scalars["price_adjustment_reason"],
            acceleration_days_paid=scalars.get("acceleration_days_paid"),
        )
        if scalars["is_final"] == "retention_release":
            # GCC 39.1: each assessed uncorrected-defect cost rides
            # on the release claim as its own named deduction line.
            for defect in self.store.open_defect_notices(contract_id):
                cost = assessed_cost(defect)
                if cost is not None:
                    self.store.add_deduction(claim_id, None, ZERO, cost, defect_cost_deduction_reason(defect))
        claim = self.store.get_claim(claim_id)
        self.store.audit(
            contract_id, "claim_created", f"claim {claim['number']} {period['period_from']}..{period['period_to']}"
        )
        return redirect(f"/claims/{claim_id}")

    def _variation_snapshot(self, contract: Row) -> list[dict[str, Any]]:
        """Approved VOs as they stand now, for a claim snapshot."""
        return [
            {
                "number": v["number"],
                "title": v["title"],
                "approval_date": v["approval_date"],
                "approval_ref": v["approval_ref"],
                "value": str(v["value"]),
                "lines": [{"code": line["code"]} for line in v["lines"]],
            }
            for v in self.store.list_variations(contract["id"])
            if v["approved"] and not v.get("withdrawn")
        ]

    def _project_deductions(self, contract: Row, result: Row, upto_number: int) -> list[dict[str, Any]]:
        latest = {line["code"]: line["cum_qty"] for line in result["lines"]}
        rows = []
        for other in self.store.list_claims(contract["id"]):
            if other["number"] > upto_number or other["status"] == "superseded":
                continue
            for deduction in self.store.list_deductions(other["id"]):
                code = deduction["item_code"]
                resolved = self._deduction_resolved(other, deduction, latest)
                rows.append(
                    {
                        "claim_number": other["number"],
                        "item_code": code,
                        "qty_deducted": str(deduction["qty_deducted"]),
                        "amount_deducted": str(deduction["amount_deducted"]),
                        "reason": deduction["reason"],
                        "resolved": resolved,
                    }
                )
        return rows
