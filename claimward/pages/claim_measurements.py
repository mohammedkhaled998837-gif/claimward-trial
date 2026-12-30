"""Measurement entry for a draft claim: quantities, imports, sheets."""

from __future__ import annotations

from decimal import Decimal

from .. import importing
from ..domain import stale_price_index_errors
from ..money import ZERO, parse_decimal
from ..store_contracts import MAX_TITLE_CHARS
from .common import Files, Form, PageHost, Response, Row, _first, delimiter_text, error_page, esc, page, redirect


def _measured_date_error(claim: Row, measured_on: str) -> str | None:
    """Named refusal when a measurement date is outside the claim period.

    The sheet date is the evidence date for the quantities claimed in
    that period (a 2026-01-01 sheet landed silently in a
    March 2027 claim).  A blank date records no date and stays allowed;
    the engineer corrects the date or the claim period on screen.
    """
    if not measured_on:
        return None
    if claim["period_from"] <= measured_on <= claim["period_to"]:
        return None
    return (
        f"تاريخ الحصر {measured_on} برّه فترة المستخلص "
        f"{claim['period_from']} إلى {claim['period_to']} — "
        f"measurement date {measured_on} is outside the claim "
        f"period {claim['period_from']} to {claim['period_to']}; "
        "correct the measurement date or the claim period, "
        "nothing was saved"
    )


class ClaimMeasurementsMixin(PageHost):
    def update_quantities(self, claim_id: int, form: Form) -> Response:
        claim = self.store.get_claim(claim_id)
        if not claim or claim["status"] != "draft":
            return error_page(
                ["الكميات تتعدل في المسودة بس — only a draft claim's quantities can change"], f"/claims/{claim_id}"
            )
        contract = self.store.get_contract(claim["contract_id"])
        quantities, errors = self._parse_quantities(contract, form, before_number=claim["number"])
        scalars, scalar_errors = self._parse_claim_scalars(
            form,
            contract,
            previous_delay=self._previous_delay(
                claim["contract_id"], before_number=claim["number"], supersedes_id=claim.get("supersedes_id")
            ),
        )
        errors += scalar_errors
        errors += stale_price_index_errors(contract, claim["period_from"], claim["period_to"])
        if not scalar_errors:
            errors += self._kind_errors(
                contract,
                scalars["is_final"],
                claim["period_from"],
                exclude_claim_id=claim_id,
                supersedes_id=claim.get("supersedes_id"),
            )
            errors += self._manual_amount_errors(
                contract,
                scalars["retention_release"],
                scalars["advance_recovery"],
                scalars["is_final"],
                quantities=quantities,
                before_number=claim["number"],
                period_to=claim["period_to"],
            )
            errors += self._negative_correction_errors(
                contract, quantities, _first(form, "correction_reason").strip(), before_number=claim["number"]
            )
        if errors:
            return error_page(errors, f"/claims/{claim_id}")
        try:
            self.store.update_claim_quantities(
                claim_id,
                quantities,
                scalars["delay_days"],
                scalars["retention_release"],
                scalars["advance_recovery"],
                2 if scalars["is_final"] == "retention_release" else scalars["is_final"],
                completion_certificate_date=scalars["completion_certificate_date"],
                delay_days_reason=scalars["delay_days_reason"],
                replace=True,
                prepared_by=(_first(form, "prepared_by").strip() if "prepared_by" in form else None),
                consultant_name=(_first(form, "consultant_name").strip() if "consultant_name" in form else None),
                correction_reason=(_first(form, "correction_reason").strip() if "correction_reason" in form else None),
                price_adjustment_manual=scalars["price_adjustment_manual"],
                price_adjustment_reason=scalars["price_adjustment_reason"],
                acceleration_days_paid=(
                    scalars.get("acceleration_days_paid") if scalars.get("acceleration_days_paid") is not None else ""
                ),
            )
        except ValueError as exc:
            return error_page([str(exc)], f"/claims/{claim_id}")
        return redirect(f"/claims/{claim_id}?saved=1")

    def import_measurements(self, claim_id: int, files: Files, form: Form | None = None) -> Response:
        claim = self.store.get_claim(claim_id)
        if not claim or claim["status"] != "draft":
            return error_page(["الحصر يُستورد لمسودة بس", "0 imported"], f"/claims/{claim_id}")
        filename, data = files.get("measurements_file", ("", b""))
        if not filename:
            return error_page(["اختار ملف الحصر", "0 imported"], f"/claims/{claim_id}")
        encoding = _first(form or {}, "encoding")
        if not filename.lower().endswith(".xlsx") and encoding not in importing.ENCODINGS:
            return error_page(
                ["اختر ترميز الملف صراحة: UTF-8 أو Windows-1256", "0 imported — ما دخلش حاجة"], f"/claims/{claim_id}"
            )
        sha256 = importing.file_hash(data)
        if self.store.file_already_imported(claim["contract_id"], "measurements", sha256):
            return error_page(
                [
                    "الملف ده اتستورد قبل كده — this exact file was already "
                    "imported; applying it again would double-count the "
                    "measurements, so it is rejected and totals do not change",
                    "0 imported — ما دخلش حاجة جديدة",
                ],
                f"/claims/{claim_id}",
            )
        items = self.store.list_items(claim["contract_id"])
        by_code = {i["code"]: i for i in items}
        _, per_item = self.store.previous_position(claim["contract_id"], before_number=claim["number"])
        previous_quantities = {code: pos["cum_qty"] for code, pos in per_item.items()}
        rows, errors, info = importing.parse_measurements(
            filename,
            data,
            by_code.keys(),
            encoding=encoding or "utf-8",
            expected_claim_no=claim["number"],
            previous_quantities=previous_quantities,
        )
        if errors:
            return error_page(
                [f"سطر {e['row']}: {e['message']}" for e in errors] + ["0 imported — ما اتغيّرتش أي كمية"],
                f"/claims/{claim_id}",
            )
        date_errors = [
            f"سطر {r['row']}: {_measured_date_error(claim, r['measured_on'])}"
            for r in rows
            if _measured_date_error(claim, r["measured_on"])
        ]
        if date_errors:
            return error_page(date_errors + ["0 imported — ما اتغيّرتش أي كمية"], f"/claims/{claim_id}")
        negative = [r for r in rows if r.get("needs_confirmation")]
        if negative and _first(form or {}, "confirm_negative") != "1":
            details = [
                f"سطر {r['row']}: بند {r['code']} كمية حالية سالبة "
                f"{r['current_qty']} — تصحيح عمل سبق اعتماده (GCC 44.6)؟ "
                f"السبب المكتوب: {r['notes']}"
                for r in negative
            ]
            return error_page(
                details
                + [
                    "قرار مطلوب: علّم تأكيد الكمية السالبة في "
                    "نموذج الاستيراد لو ده تصحيح مقصود، واتأكد إنه "
                    "مش متسجل كمان كخصم استشاري فيتخصم مرتين",
                    "0 imported — ما دخلش حاجة",
                ],
                f"/claims/{claim_id}",
            )
        quantities = dict(self.store.claim_quantities(claim_id))
        for row in rows:
            item = by_code[row["code"]]
            prev_qty = previous_quantities.get(row["code"], ZERO)
            quantities[item["id"]] = prev_qty + row["current_qty"]
        sheets = [
            (
                by_code[row["code"]]["id"],
                row["location"],
                row["dimensions"],
                row["count"],
                row["current_qty"],
                row["measured_on"],
                row["measured_by"],
                row["notes"],
            )
            for row in rows
            if row["location"] or row["dimensions"] or row["measured_on"] or row["notes"]
        ]
        # One transaction: quantities, sheets, file record and audit land
        # together or not at all (a kill mid-import cannot leave sheets
        # behind with no imported-file record to stop a double import).
        self.store.apply_measurement_import(
            claim_id,
            quantities,
            Decimal(claim["delay_days_cumulative"]),
            Decimal(claim["retention_release_manual"]),
            Decimal(claim["advance_recovery_manual"]),
            claim["is_final"],
            sheets,
            claim["contract_id"],
            sha256,
            filename,
            f"claim {claim['number']}: {len(rows)} rows from {filename}",
            replace_item_ids=[by_code[row["code"]]["id"] for row in rows],
        )
        return redirect(f"/claims/{claim_id}?imported={len(rows)}")

    def check_measurements(self, contract_id: int, files: Files, form: Form | None = None) -> Response:
        """Validate a measurement file before any claim exists (CP-11).

        Records nothing: no claim is created, no quantity changes, and
        the file is not marked imported, so the same file can still be
        imported into the draft claim afterwards.
        """
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["العقد غير موجود"], status=404)
        filename, data = files.get("measurements_file", ("", b""))
        if not filename:
            return error_page(["اختار ملف الحصر", "0 imported"], f"/contracts/{contract_id}")
        encoding = _first(form or {}, "encoding")
        if not filename.lower().endswith(".xlsx") and encoding not in importing.ENCODINGS:
            return error_page(
                ["اختر ترميز الملف صراحة: UTF-8 أو Windows-1256", "0 imported — ما دخلش حاجة"],
                f"/contracts/{contract_id}",
            )
        items = self.store.list_items(contract_id)
        rows, errors, info = importing.parse_measurements(
            filename, data, [i["code"] for i in items], encoding=encoding or "utf-8"
        )
        delimiter_label = delimiter_text(filename, info)
        if errors:
            items_html = "".join(f"<li>سطر {e['row']}: {esc(e['message'])}</li>" for e in errors)
            body = f"""
<p><a href='/contracts/{contract_id}'>← العقد</a></p>
<h1>فحص ملف الحصر — Measurement file check</h1>
<div class='err'><strong>الملف فيه {len(errors)} غلطة — 0 imported،
ما اتسجلتش أي كمية وما اتعملش مستخلص. {len(errors)} error(s);
0 imported; no claim was created.</strong>
<ul>{items_html}</ul>
<p>صلّح الملف وافحصه تاني، وبعدين استورده جوه مسودة المستخلص.</p></div>
<p>الملف: {esc(filename)} | الترميز encoding:
{esc(encoding or "xlsx")} | الفاصل delimiter:
<code>{esc(delimiter_label)}</code> | سطور سليمة: {len(rows)}</p>"""
            return page("فحص ملف الحصر", body)
        body = f"""
<p><a href='/contracts/{contract_id}'>← العقد</a></p>
<h1>فحص ملف الحصر — Measurement file check</h1>
<div class='ok'><strong>الملف سليم: {len(rows)} سطر حصر من غير غلطات —
0 imported لحد دلوقتي، لأن الفحص ما بيسجّلش حاجة. The file is clean
({len(rows)} measurement rows); 0 imported so far because checking
records nothing.</strong>
<p>أنشئ مسودة المستخلص واستورد الملف جواها عشان الكميات تتسجل.</p></div>
<p>الملف: {esc(filename)} | الترميز encoding:
{esc(encoding or "xlsx")} | الفاصل delimiter:
<code>{esc(delimiter_label)}</code></p>"""
        return page("فحص ملف الحصر", body)

    def add_measurement_sheet(self, claim_id: int, form: Form) -> Response:
        claim = self.store.get_claim(claim_id)
        if not claim or claim["status"] in ("certified", "superseded"):
            return error_page(["المستخلص المعتمد مقفول"], f"/claims/{claim_id}")
        errors = []
        try:
            quantity: Decimal | None = parse_decimal(_first(form, "quantity"), "quantity")
        except ValueError as exc:
            errors.append(str(exc))
            quantity = None
        if quantity is not None and quantity <= 0:
            errors.append(
                f"كمية كشف الحصر {quantity} مش موجبة — measurement "
                f"sheet quantity {quantity} is not positive; a "
                "negative correction of previously certified work "
                "goes through the claim quantities with a written "
                "reason (GCC 44.6), not a measurement sheet; "
                "nothing was saved"
            )
        location = _first(form, "location").strip()
        dimensions = _first(form, "dimensions").strip()
        count = _first(form, "count").strip()
        measured_by = _first(form, "measured_by").strip()
        errors.extend(importing.sheet_field_errors(location, dimensions, count, measured_by))
        if not location and not dimensions:
            errors.append(
                "كشف الحصر من غير مكان ولا أبعاد مش دليل — a "
                "measurement sheet with empty location and empty "
                "dimensions records no evidence; write the location "
                "or the dimensions that were measured, nothing was "
                "saved"
            )
        mismatch = importing.sheet_dimensions_mismatch(dimensions, count, quantity)
        if mismatch and _first(form, "confirm_sanity") != "1":
            errors.append(mismatch)
        measured_on = _first(form, "measured_on").strip()
        if measured_on:
            try:
                measured_on = importing.parse_date(measured_on, "date")
            except ValueError as exc:
                errors.append(str(exc))
            else:
                date_error = _measured_date_error(claim, measured_on)
                if date_error:
                    errors.append(date_error)
        if not (location or dimensions or count or measured_on or measured_by):
            errors.append(
                "كشف الحصر من غير أي دليل — measurement sheet has "
                "no evidence: write at least one of location, "
                "dimensions, count, measured_on or measured_by; a "
                "quantity alone is not a measurement sheet, "
                "nothing was saved"
            )
        item_id = _first(form, "item_id")
        if not item_id.isdigit():
            errors.append("اختار البند — choose the item")
        elif int(item_id) not in {i["id"] for i in self.store.list_items(claim["contract_id"])}:
            errors.append("البند مش من بنود العقد ده — item does not belong to this contract")
        notes = _first(form, "notes").strip()
        if len(notes) > MAX_TITLE_CHARS:
            errors.append(
                f"ملحوظات كشف الحصر {len(notes)} حرف، فوق حد "
                f"{MAX_TITLE_CHARS} حرف — measurement sheet notes are "
                f"{len(notes)} characters, over the {MAX_TITLE_CHARS}-"
                "character limit; shorten them, nothing was saved"
            )
        if errors:
            return error_page(errors, f"/claims/{claim_id}")
        self.store.add_measurement_sheet(
            claim_id, int(item_id), location, dimensions, count, quantity, measured_on, measured_by, notes=notes
        )
        self.store.audit(
            claim["contract_id"], "measurement_sheet_added", f"claim {claim['number']} quantity {quantity}"
        )
        return redirect(f"/claims/{claim_id}?saved=1")
