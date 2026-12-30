"""Variation order import, withdrawal, amendment, and BOQ reversal."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from .. import importing
from ..field_names import noncanonical_numbered_field_error, numbered_field
from ..money import fmt, parse_decimal
from ..store_contracts import reason_too_long
from .common import PageHost, _first, error_page, full_qty_rate_change_question, redirect


class VariationActionsMixin(PageHost):
    def import_variation(
        self,
        contract_id: int,
        files: dict[str, tuple[str, bytes]],
        form: dict[str, Any],
    ) -> tuple[int, str, bytes, dict[str, str]]:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["Contract not found"], status=404)
        filename, data = files.get("variation_file", ("", b""))
        if not filename:
            return error_page(["Choose the variation order file", "0 imported"], f"/contracts/{contract_id}")
        encoding = _first(form, "encoding")
        if not filename.lower().endswith(".xlsx") and encoding not in importing.ENCODINGS:
            return error_page(
                ["Choose the file encoding explicitly: UTF-8 or Windows-1256", "0 imported — nothing was imported"],
                f"/contracts/{contract_id}",
            )
        sha256 = importing.file_hash(data)
        if self.store.file_already_imported(contract_id, "variation", sha256):
            return error_page(
                [
                    "This file was already imported — applying it again would double the variation",
                    "0 imported — nothing new was imported",
                ],
                f"/contracts/{contract_id}",
            )
        vo, errors, info = importing.parse_variation(filename, data, encoding=encoding or "utf-8")
        if errors or not vo or not vo["lines"]:
            return error_page(
                [f"Row {e['row']}: {e['message']}" for e in errors] + ["0 imported — no variation order was recorded"],
                f"/contracts/{contract_id}",
            )
        existing_numbers = {v["number"] for v in self.store.list_variations(contract_id)}
        if vo["number"] in existing_numbers:
            return error_page(
                [
                    f"Variation order number {vo['number']} already exists "
                    "(a withdrawn VO keeps its number reserved); amend it "
                    "or record the correction under a new number instead "
                    "of importing it twice",
                    "0 imported — nothing new was imported",
                ],
                f"/contracts/{contract_id}",
            )
        existing_items = {i["code"]: i for i in self.store.list_items(contract_id)}
        existing_codes = set(existing_items)
        resolution = _first(form, "vo_resolution")
        for line in vo["lines"]:
            existing_item = existing_items.get(line["code"])
            if existing_item and line["rate"] is not None and Decimal(line["rate"]) != Decimal(existing_item["rate"]):
                qty = Decimal(line["qty_delta"])
                if resolution == "additional_qty_boq_rate":
                    line["rate"] = None  # additional qty at the BOQ rate
                    line["description"] = ""
                    line["unit"] = ""
                elif resolution in ("rate_change", "rate_change_includes_certified"):
                    pass  # recorded as an approved rate change, scope stored on the VO line
                else:
                    return error_page(
                        [
                            f"The variation order line uses existing code "
                            f"{line['code']} at a new rate {line['rate']} instead of "
                            f"the BOQ rate {existing_item['rate']} — a decision is "
                            f"required (GCC 42): additional quantity of the current item "
                            f"at the BOQ rate = {fmt(qty * Decimal(existing_item['rate']))}, "
                            f"or a new item with its own code at the approved rate = "
                            f"{fmt(qty * Decimal(line['rate']))}, or an approved rate "
                            f"change for the current item. Choose the resolution in the "
                            f"import form or change the code in the file.",
                            "0 imported — no variation order item was added",
                        ],
                        f"/contracts/{contract_id}",
                    )
        if _first(form, "confirm_full_qty_rate_change") != "1":
            for line in vo["lines"]:
                existing_item = existing_items.get(line["code"])
                if existing_item and line["rate"] is not None:
                    question = full_qty_rate_change_question(
                        existing_item, Decimal(line["qty_delta"]), Decimal(line["rate"])
                    )
                    if question:
                        return error_page(
                            [question, "0 imported — no variation order was recorded"], f"/contracts/{contract_id}"
                        )
        line_errors: list[str] = []
        for line in vo["lines"]:
            if line["code"] in existing_codes:
                if Decimal(existing_items[line["code"]]["boq_qty"]) + Decimal(line["qty_delta"]) < 0:
                    line_errors.append(
                        f"Row {line['row']}: quantity of item {line['code']} "
                        "after the variation order would become negative"
                    )
            else:
                if not line["description"] or not line["unit"]:
                    line_errors.append(f"Row {line['row']}: new item {line['code']} needs a description and a unit")
                if line["rate"] is None:
                    line_errors.append(f"Row {line['row']}: new item {line['code']} needs a rate")
                if Decimal(line["qty_delta"]) <= 0:
                    line_errors.append(f"Row {line['row']}: quantity of new item {line['code']} must be positive")
        if line_errors:
            return error_page(line_errors + ["0 imported"], f"/contracts/{contract_id}")
        try:
            self.store.create_variation(
                contract_id,
                vo["number"],
                vo["title"],
                vo["approved"],
                vo["approval_date"],
                vo["approval_ref"],
                vo["lines"],
                confirm_sanity=_first(form, "confirm_sanity") == "1",
                vo_resolution=resolution or None,
            )
        except ValueError as exc:
            return error_page([str(exc), "0 imported"], f"/contracts/{contract_id}")
        self.store.record_imported_file(contract_id, "variation", sha256, filename)
        self.store.audit(
            contract_id, "variation_recorded", f"{vo['number']} imported from {filename} approved={vo['approved']}"
        )
        return redirect(f"/contracts/{contract_id}?vo=1")

    def withdraw_variation(
        self, vo_id: int, form: dict[str, Any] | None = None
    ) -> tuple[int, str, bytes, dict[str, str]]:
        vo = self.store.get_variation(vo_id)
        if not vo:
            return error_page(["Variation order not found"], status=404)
        reason = _first(form or {}, "withdraw_reason").strip()
        if not reason:
            return error_page(
                [
                    "A variation order withdrawal reason is required — "
                    "withdrawing a variation order needs a written reason; "
                    "nothing was withdrawn"
                ],
                f"/contracts/{vo['contract_id']}",
            )
        too_long = reason_too_long("variation order withdrawal reason", reason)
        if too_long:
            return error_page([too_long], f"/contracts/{vo['contract_id']}")
        try:
            withdrawn = self.store.withdraw_variation(vo_id, reason)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{vo['contract_id']}")
        if not withdrawn:
            return error_page(
                [
                    "Cannot withdraw the variation order now: either it is "
                    "already withdrawn, or a submitted or certified claim "
                    "stands on it. Correct the claim first (corrected "
                    "version) or amend the variation order."
                ],
                f"/contracts/{vo['contract_id']}",
            )
        self.store.audit(vo["contract_id"], "variation_withdrawn", f"{vo['number']}: {reason}")
        return redirect(f"/contracts/{vo['contract_id']}?vo=1")

    def amend_variation(self, vo_id: int, form: dict[str, Any]) -> tuple[int, str, bytes, dict[str, str]]:
        vo = self.store.get_variation(vo_id)
        if not vo:
            return error_page(["Variation order not found"], status=404)
        approval_date = _first(form, "approval_date").strip()
        approval_ref = _first(form, "approval_ref").strip()
        errors: list[str] = []
        if vo["approved"] and (not approval_date or not approval_ref):
            errors.append("An approved variation order keeps its approval date and reference")
        if approval_date:
            try:
                approval_date = importing.parse_date(approval_date, "approval date")
            except ValueError as exc:
                errors.append(str(exc))
        full = next((v for v in self.store.list_variations(vo["contract_id"]) if v["id"] == vo_id), vo)
        # A line field under a noncanonical spelling of a real line
        # (line_qty_01, an Arabic-Indic digit spelling, line_rate_+1),
        # or naming a line that is not on this VO, must never vanish
        # silently while the canonical value saves: it is refused by
        # name, nothing
        # is saved.  A blank such field entered nothing and stays
        # harmless.  Ids compare as text, so a 5000-digit field is
        # refused by name instead of crashing int() conversion.
        known_ids = {str(line["id"]) for line in full.get("lines", [])}
        for field in sorted(form):
            parsed = numbered_field(field, ("line_qty", "line_rate"))
            if parsed is None:
                continue
            entered = _first(form, field).strip()
            spelling_error = noncanonical_numbered_field_error(
                field, entered, ("line_qty", "line_rate"), "variation line"
            )
            if spelling_error:
                errors.append(spelling_error)
                continue
            if not entered or parsed[1] in known_ids:
                continue
            errors.append(
                f"Field {field} has value {entered} for line {parsed[1]}, "
                f"and that line does not exist on this variation order; "
                f"the value would vanish unnamed. Nothing was saved."
            )
        line_edits: dict[int, tuple[Decimal, Decimal | None]] = {}
        for line in full.get("lines", []):
            qty_raw = _first(form, f"line_qty_{line['id']}").strip()
            rate_raw = _first(form, f"line_rate_{line['id']}").strip()
            if not qty_raw:
                errors.append(
                    f"Line {line['code']}: the quantity field is blank — "
                    "a blank quantity is an error and is never filled in"
                )
                continue
            try:
                qty_delta = parse_decimal(qty_raw, f"line {line['code']} qty_delta")
            except ValueError as exc:
                errors.append(str(exc))
                continue
            rate = None
            if rate_raw:
                try:
                    rate = parse_decimal(rate_raw, f"line {line['code']} rate")
                except ValueError as exc:
                    errors.append(str(exc))
                    continue
            line_edits[line["id"]] = (qty_delta, rate)
        if errors:
            return error_page(errors, f"/contracts/{vo['contract_id']}")
        try:
            changes = self.store.amend_variation(
                vo_id,
                _first(form, "title").strip(),
                approval_date,
                approval_ref,
                line_edits,
                confirm_sanity=_first(form, "confirm_sanity") == "1",
            )
        except ValueError as exc:
            return error_page(str(exc).split("; "), f"/contracts/{vo['contract_id']}")
        self.store.audit(
            vo["contract_id"],
            "variation_amended",
            f"{vo['number']}: " + ("; ".join(changes) if changes else "no change"),
        )
        return redirect(f"/contracts/{vo['contract_id']}?vo=1")

    def reverse_boq(self, contract_id: int) -> tuple[int, str, bytes, dict[str, str]]:
        if not self.store.delete_boq_items(contract_id):
            return error_page(
                [
                    "Cannot reverse the BOQ import: claims or variation "
                    "orders are built on it. Delete the drafts and withdraw "
                    "the variation orders first, or correct the items one "
                    "by one."
                ],
                f"/contracts/{contract_id}",
            )
        self.store.audit(contract_id, "boq_import_reversed", "")
        return redirect(f"/contracts/{contract_id}?saved=1")

    def delete_item(self, contract_id: int, item_id: int) -> tuple[int, str, bytes, dict[str, str]]:
        try:
            deleted = self.store.delete_item(contract_id, item_id)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}")
        if not deleted:
            return error_page(
                ["Item is used in a claim; correct the claim instead"],
                f"/contracts/{contract_id}",
            )
        self.store.audit(contract_id, "item_deleted", f"item {item_id}")
        return redirect(f"/contracts/{contract_id}?saved=1")
