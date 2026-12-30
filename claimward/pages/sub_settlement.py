"""Subcontractor claim withdrawal, supersession, cancellation, and payment."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any, cast

from .. import importing
from ..domain import from_jsonable
from ..money import ZERO, parse_decimal
from .common import PageHost, Response, _first, error_page, redirect


class SubSettlementMixin(PageHost):
    def sub_withdraw(self, claim_id: int) -> tuple[int, str, bytes, dict[str, str]]:
        claim = self.store.get_sub_claim(claim_id)
        if not claim:
            return cast(Response, self._ghost_sub_claim(claim_id))
        if claim["status"] != "submitted":
            return error_page(
                ["Refused — sub-claim is not submitted, so it cannot be withdrawn"],
                f"/subclaims/{claim_id}",
            )
        self.store.set_sub_claim_status(claim_id, "draft")
        return redirect(f"/subclaims/{claim_id}")

    def sub_supersede(self, claim_id: int, form: dict[str, Any]) -> tuple[int, str, bytes, dict[str, str]]:
        claim = self.store.get_sub_claim(claim_id)
        if not claim:
            return cast(Response, self._ghost_sub_claim(claim_id))
        reason = _first(form, "reason").strip()
        if claim["status"] != "certified" or not reason:
            return error_page(
                ["Refused — a superseding version is only for a certified sub-claim and needs a written reason"],
                f"/subclaims/{claim_id}",
            )
        later = [
            c
            for c in self.store.list_sub_claims(claim["subcontract_id"])
            if c["number"] > claim["number"] and c["status"] == "certified"
        ]
        if later:
            return error_page(
                [
                    f"Refused — sub-claim {later[0]['number']} is already certified "
                    "on top of this one; supersede the latest claim first "
                    "so cumulative figures stay consistent; nothing was saved"
                ],
                f"/subclaims/{claim_id}",
            )
        try:
            new_id = self.store.supersede_sub_claim(claim_id, reason)
        except ValueError as exc:
            return error_page([str(exc)], f"/subclaims/{claim_id}")
        if new_id is None:
            return error_page(["Already superseded; nothing saved"], f"/subclaims/{claim_id}")
        return redirect(f"/subclaims/{new_id}")

    def sub_cancel(self, claim_id: int) -> tuple[int, str, bytes, dict[str, str]]:
        claim = self.store.get_sub_claim(claim_id)
        if not claim:
            return cast(Response, self._ghost_sub_claim(claim_id))
        if claim["status"] != "draft":
            return error_page(
                ["Refused — only a draft sub-claim can be cancelled"],
                f"/subclaims/{claim_id}",
            )
        if claim.get("supersedes_id"):
            return error_page(
                [
                    "Refused — a superseding draft cannot be "
                    "cancelled; it carries the certified claim's deductions "
                    "and payments. Correct it and certify, or supersede "
                    "again"
                ],
                f"/subclaims/{claim_id}",
            )
        self.store.set_sub_claim_status(claim_id, "cancelled")
        return redirect(f"/subcontractors/{claim['subcontract_id']}")

    def sub_payment(self, claim_id: int, form: dict[str, Any]) -> tuple[int, str, bytes, dict[str, str]]:
        claim = self.store.get_sub_claim(claim_id)
        if not claim:
            return cast(Response, self._ghost_sub_claim(claim_id))
        if claim["status"] != "certified":
            return error_page(
                ["Refused — payment is only for a certified sub-claim"],
                f"/subclaims/{claim_id}",
            )
        try:
            amount = parse_decimal(_first(form, "amount"), "amount")
            paid_date = importing.parse_date(_first(form, "paid_date"), "paid_date")
        except ValueError as exc:
            return error_page([str(exc)], f"/subclaims/{claim_id}")
        reference = _first(form, "reference").strip()
        if not reference or amount <= 0:
            return error_page(
                ["Refused — a payment reference and a positive amount are required; nothing was saved"],
                f"/subclaims/{claim_id}",
            )
        # Compare with the first certificate in the chain: a real
        # payment made after the original certificate and recorded
        # late, after a correction certificate, is not refused.
        first_certified = self.store.sub_first_certified_date(claim) or claim["certified_date"]
        if paid_date < first_certified:
            return error_page(
                ["Refused — payment date before certification date; nothing was saved"],
                f"/subclaims/{claim_id}",
            )
        summary = from_jsonable(json.loads(claim["snapshot_json"]))["summary"]
        paid = sum((Decimal(p["amount"]) for p in self.store.list_sub_payments(claim_id) if not p["reversed"]), ZERO)
        if paid + amount > Decimal(summary["net_payable"]):
            return error_page(
                [f"Refused — overpayment: balance is {Decimal(summary['net_payable']) - paid}; nothing was saved"],
                f"/subclaims/{claim_id}",
            )
        try:
            self.store.add_sub_payment(claim_id, amount, paid_date, reference)
        except ValueError as exc:
            return error_page([str(exc)], f"/subclaims/{claim_id}")
        return redirect(f"/subclaims/{claim_id}")

    def sub_payment_reverse(
        self, claim_id: int, payment_id: int, form: dict[str, Any]
    ) -> tuple[int, str, bytes, dict[str, str]]:
        reason = _first(form, "reason").strip()
        if not reason:
            return error_page(
                ["Refused — a reason for reversing the payment is required; nothing changed"],
                f"/subclaims/{claim_id}",
            )
        row = next((pay for pay in self.store.list_sub_payments(claim_id) if pay["id"] == payment_id), None)
        if row is None:
            return error_page(
                ["Refused — payment does not belong to this sub-claim; nothing changed"],
                f"/subclaims/{claim_id}",
            )
        if row["reversed"]:
            return error_page(
                ["Refused — payment already reversed; history is preserved; nothing changed"],
                f"/subclaims/{claim_id}",
            )
        try:
            self.store.reverse_sub_payment(payment_id, reason, _first(form, "reversed_on"))
        except ValueError as exc:
            return error_page([str(exc)], f"/subclaims/{claim_id}")
        return redirect(f"/subclaims/{claim_id}")
