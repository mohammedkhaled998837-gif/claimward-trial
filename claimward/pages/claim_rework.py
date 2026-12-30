"""Claim correction, cancellation, return, rework, and supersession."""

from __future__ import annotations

import sqlite3
from decimal import Decimal

from .. import importing
from ..store_contracts import reason_too_long
from .common import Form, PageHost, Response, _first, error_page, redirect


class ClaimReworkMixin(PageHost):
    def delete_deduction(self, claim_id: int, deduction_id: int) -> Response:
        claim = self.store.get_claim(claim_id)
        deduction = self.store.get_deduction(deduction_id)
        if not claim or claim["status"] != "submitted" or not deduction or deduction["claim_id"] != claim_id:
            return error_page(
                [
                    "deductions are corrected before certification and "
                    "only through their own claim; after that, supersede "
                    "the claim. Nothing was deleted."
                ],
                f"/claims/{claim_id}",
            )
        self.store.delete_deduction(deduction_id)
        self.store.audit(
            claim["contract_id"],
            "deduction_deleted",
            f"claim {claim['number']}: qty "
            f"{deduction['qty_deducted']} amount "
            f"{deduction['amount_deducted']} — "
            f"{deduction['reason']}",
        )
        return redirect(f"/claims/{claim_id}?saved=1")

    def delete_measurement_sheet(self, claim_id: int, sheet_id: int) -> Response:
        claim = self.store.get_claim(claim_id)
        sheet = self.store.get_measurement_sheet(sheet_id)
        if not claim or claim["status"] in ("certified", "superseded") or not sheet or sheet["claim_id"] != claim_id:
            return error_page(
                [
                    "the certified claim is locked — supersede a certified claim to "
                    "correct it; a sheet is deleted only through its "
                    "own claim. Nothing was deleted."
                ],
                f"/claims/{claim_id}",
            )
        self.store.delete_measurement_sheet(sheet_id)
        self.store.audit(
            claim["contract_id"], "measurement_sheet_deleted", f"claim {claim['number']} quantity {sheet['quantity']}"
        )
        return redirect(f"/claims/{claim_id}?saved=1")

    def cancel_claim(self, claim_id: int) -> Response:
        claim = self.store.get_claim(claim_id)
        if not claim:
            return error_page(["claim not found"], status=404)
        contract_id = claim["contract_id"]
        if not self.store.delete_claim(claim_id):
            return error_page(
                ["only a draft claim can be cancelled; a certified claim is superseded, not deleted"],
                f"/claims/{claim_id}",
            )
        self.store.audit(
            contract_id, "claim_cancelled", f"draft claim {claim['number']} cancelled; its number is not reused"
        )
        return redirect(f"/contracts/{contract_id}?saved=1")

    def return_claim(self, claim_id: int, form: Form) -> Response:
        claim = self.store.get_claim(claim_id)
        if not claim or claim["status"] != "submitted":
            return error_page(
                ["only a submitted, uncertified claim can be returned"],
                f"/claims/{claim_id}",
            )
        errors = []
        return_date = _first(form, "return_date").strip()
        return_reason = _first(form, "return_reason").strip()
        if not return_date:
            errors.append("return_date is required")
        else:
            try:
                return_date = importing.parse_date(return_date, "return date")
            except ValueError as exc:
                errors.append(str(exc))
        if not return_reason:
            errors.append("a returned claim needs the written return reason")
        too_long = reason_too_long("return reason", return_reason)
        if too_long:
            errors.append(too_long)
        if errors:
            return error_page(errors, f"/claims/{claim_id}")
        self.store.return_claim(claim_id, return_date, return_reason)
        self.store.audit(
            claim["contract_id"],
            "claim_returned",
            f"claim {claim['number']} v{claim.get('version', 1)} returned {return_date}: {return_reason}",
        )
        return redirect(f"/claims/{claim_id}?saved=1")

    def undo_return_claim(self, claim_id: int) -> Response:
        claim = self.store.get_claim(claim_id)
        if not claim or claim["status"] != "returned":
            return error_page(["claim is not returned"], f"/claims/{claim_id}")
        if not self.store.undo_return_claim(claim_id):
            return error_page(
                [
                    "A reworked "
                    "version stands on this return; cancel its draft "
                    "first or continue with it. Nothing was changed."
                ],
                f"/claims/{claim_id}",
            )
        self.store.audit(
            claim["contract_id"],
            "claim_return_undone",
            f"claim {claim['number']} return undone (was: {claim.get('return_reason')})",
        )
        return redirect(f"/claims/{claim_id}?saved=1")

    def rework_claim(self, claim_id: int) -> Response:
        claim = self.store.get_claim(claim_id)
        if not claim or claim["status"] != "returned":
            return error_page(
                ["only a returned claim is reworked as a new version"],
                f"/claims/{claim_id}",
            )
        existing = [
            c
            for c in self.store.list_claims(claim["contract_id"])
            if c.get("rework_of_id") == claim_id and c["status"] in ("draft", "submitted", "certified")
        ]
        if existing:
            return error_page(
                [f"A reworked version already exists (version {existing[0]['version']}) — continue with it."],
                f"/claims/{existing[0]['id']}",
            )
        rework_id = self.store.create_rework_claim(claim)
        self.store.audit(
            claim["contract_id"],
            "claim_rework_issued",
            f"claim {claim['number']} reworked version "
            f"{claim.get('version', 1) + 1} issued after "
            f"return: {claim.get('return_reason')}",
        )
        return redirect(f"/claims/{rework_id}?saved=1")

    def supersede_claim(self, claim_id: int) -> Response:
        claim = self.store.get_claim(claim_id)
        if not claim or claim["status"] != "certified":
            return error_page(
                ["only a certified claim is superseded by a corrected version"],
                f"/claims/{claim_id}",
            )
        existing = [c for c in self.store.list_claims(claim["contract_id"]) if c.get("supersedes_id") == claim_id]
        if existing:
            corrected = existing[0]
            return error_page(
                [
                    f"A corrected version already exists "
                    f"(version {corrected['version']}, {corrected['status']}); "
                    f"continue with it or cancel its draft first. "
                    f"Nothing was changed."
                ],
                f"/claims/{corrected['id']}",
            )
        later_certified = [
            cl
            for cl in self.store.list_claims(claim["contract_id"])
            if cl["number"] > claim["number"] and cl["status"] == "certified"
        ]
        if later_certified:
            return error_page(
                [
                    "A later certified claim stands on these figures, so this claim cannot be "
                    "superseded. Correct it with a negative quantity in the next claim, with a "
                    "written reason; the closed period stays as certified."
                ],
                f"/claims/{claim_id}",
            )
        snapshot = self._snapshot(claim, "certified")
        items = {i["code"]: i for i in self.store.list_items(claim["contract_id"])}
        quantities = {}
        for line in snapshot["lines"]:
            item = items.get(line["code"])
            if item:
                quantities[item["id"]] = Decimal(line["cum_qty"])
        try:
            corrected_id = self.store.create_corrected_claim(claim, quantities)
        except sqlite3.IntegrityError:
            # A corrected version landed between the check above and
            # this insert: refuse by name, never drop the request.
            existing = [c for c in self.store.list_claims(claim["contract_id"]) if c.get("supersedes_id") == claim_id]
            target = f"/claims/{existing[0]['id']}" if existing else f"/claims/{claim_id}"
            return error_page(
                ["A corrected version already exists; continue with it. Nothing was changed."],
                target,
            )
        self.store.audit(
            claim["contract_id"],
            "claim_supersede_issued",
            f"claim {claim['number']} corrected version {claim.get('version', 1) + 1} issued",
        )
        return redirect(f"/claims/{corrected_id}?saved=1")
