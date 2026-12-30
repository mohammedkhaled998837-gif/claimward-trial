"""Split from web.py without behavior change."""

from __future__ import annotations

import csv
from decimal import Decimal
from typing import Any

from .. import importing
from ..money import (
    Rounding,
    fmt,
    fmt_qty,
    parse_decimal,
)
from ..store_contracts import MAX_TITLE_CHARS, identity_key
from .common import (
    Files,
    Form,
    PageHost,
    Response,
    _first,
    delimiter_text,
    error_page,
    esc,
    full_qty_rate_change_question,
    page,
    redirect,
)


class BoqVariationsMixin(PageHost):
    def import_boq(self, contract_id: int, files: Files, form: Form | None = None) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["العقد غير موجود"], status=404)
        if contract.get("archived"):
            return error_page(
                [
                    "العقد مؤرشف — contract is archived"
                    f" ({contract.get('archive_reason') or ''}); unarchive "
                    "it from the contract page first. Nothing was saved.",
                    "0 imported — ما دخلش حاجة",
                ],
                f"/contracts/{contract_id}",
            )
        frozen = [
            c for c in self.store.list_claims(contract_id) if c["status"] in ("submitted", "certified", "superseded")
        ]
        if frozen:
            named = ", ".join(f"claim {c['number']} ({c['status']})" for c in frozen)
            return error_page(
                [
                    f"استيراد مقايسة بعد {named} — BOQ import refused: "
                    f"{named} already stand(s) on this contract, so new "
                    "items are new scope and enter the money only "
                    "through an approved variation order with its "
                    "number, approval date and reference; record a VO "
                    "instead",
                    "0 imported — ما دخلش حاجة",
                ],
                f"/contracts/{contract_id}",
            )
        filename, data = files.get("boq_file", ("", b""))
        if not filename:
            return error_page(
                ["اختار ملف المقايسة — choose a BOQ file", "0 imported — ما دخلش حاجة"], f"/contracts/{contract_id}"
            )
        encoding = _first(form or {}, "encoding")
        if not filename.lower().endswith(".xlsx") and encoding not in importing.ENCODINGS:
            return error_page(
                [
                    "اختر ترميز الملف صراحة: UTF-8 أو Windows-1256 — choose the file encoding explicitly",
                    "0 imported — ما دخلش حاجة",
                ],
                f"/contracts/{contract_id}",
            )
        sha256 = importing.file_hash(data)
        already = self.store.file_already_imported(contract_id, "boq", sha256)
        if already:
            return error_page(
                [
                    f"الملف ده اتستورد قبل كده ({already['filename']}) — "
                    "this exact file was already imported; importing it "
                    "again would double the BOQ, so it is rejected and "
                    "totals do not change",
                    "0 imported — ما دخلش حاجة جديدة",
                ],
                f"/contracts/{contract_id}",
            )
        existing = [i["code"] for i in self.store.list_items(contract_id)]
        rows, errors, info = importing.parse_boq(filename, data, existing, encoding=encoding or "utf-8")
        try:
            preview_id = self.store.save_preview(
                contract_id,
                filename,
                rows,
                errors,
                sha256=sha256,
                delimiter=info["delimiter"],
                encoding=encoding or "utf-8",
            )
        except ValueError as exc:
            return error_page([str(exc), "0 imported — ما دخلش حاجة"], f"/contracts/{contract_id}")
        rnd = Rounding(contract["rounding_rule"])
        total = rnd.total([rnd.line_amount(r["qty"], r["rate"]) for r in rows])
        delimiter_label = delimiter_text(filename, info)
        error_block = ""
        if errors:
            items = "".join(f"<li>سطر {e['row']}: {esc(e['message'])}</li>" for e in errors)
            error_block = f"""
<div class='err'><strong>الملف فيه {len(errors)} غلطة — 0 imported،
ما اتستوردش أي بند. {len(errors)} error(s); 0 imported.</strong>
<ul>{items}</ul><p>صلّح الملف واستورده تاني.</p></div>"""
        row_html = "".join(
            f"<tr><td>{r['row']}</td><td class='code'>{esc(r['code'])}</td>"
            f"<td>{esc(r['description'])}</td><td>{esc(r['unit'])}</td>"
            f"<td class='num'>{fmt_qty(r['qty'])}</td>"
            f"<td class='num'>{fmt(r['rate'])}</td>"
            f"<td class='num'>{fmt(rnd.line_amount(r['qty'], r['rate']))}</td></tr>"
            for r in rows
        )
        confirm = ""
        decision_only = bool(errors) and all(e.get("kind") == "decision" for e in errors)
        if rows and (not errors or decision_only):
            ack = ""
            if decision_only:
                ack = (
                    "<label><input type='checkbox' name='acknowledge' "
                    "value='1' required> قرأت القرار المطلوب فوق "
                    "وأؤكده — I confirm the decision above</label>"
                )
            confirm = f"""
<form method='post' action='/contracts/{contract_id}/import-boq/confirm'>
<input type='hidden' name='preview_id' value='{preview_id}'>
{ack}
<button type='submit'>تأكيد استيراد {len(rows)} بند —
Confirm import of {len(rows)} items</button></form>"""
        body = f"""
<p><a href='/contracts/{contract_id}'>← العقد</a></p>
<h1>معاينة استيراد المقايسة — BOQ import preview</h1>
<p>الملف: {esc(filename)} | الترميز encoding: {esc(encoding or "xlsx")} |
الفاصل delimiter: <code>{esc(delimiter_label)}</code> |
بنود سليمة: {len(rows)} |
{f"سطور فاضية اتخطت blank lines skipped: {info.get('blank_lines')} |" if info.get("blank_lines") else ""}
إجمالي البنود السليمة: <span class='num'>{fmt(total)}</span>
{esc(contract["currency"])} (قارنه بقيمة العقد على الورق)</p>
{error_block}
<table><tr><th>سطر Row</th><th>البند Code</th><th>البيان</th><th>الوحدة</th>
<th>الكمية</th><th>الفئة</th><th>القيمة</th></tr>{row_html}</table>
{confirm}"""
        return page("معاينة الاستيراد", body)

    def confirm_boq(self, contract_id: int, form: Form) -> Response:
        preview_id = _first(form, "preview_id")
        preview = self.store.get_preview(int(preview_id)) if preview_id.isdigit() else None
        if not preview or preview["contract_id"] != contract_id:
            return error_page(["معاينة الاستيراد غير موجودة — preview not found"], f"/contracts/{contract_id}")
        decision_only = bool(preview["errors"]) and all(e.get("kind") == "decision" for e in preview["errors"])
        if not preview["rows"] or (preview["errors"] and not (decision_only and _first(form, "acknowledge") == "1")):
            return error_page(
                [
                    "المعاينة دي فيها غلطات أو قرار لسه ما اتأكدش — "
                    "0 imported. Errors or an unconfirmed decision; "
                    "0 imported."
                ],
                f"/contracts/{contract_id}",
            )
        # Atomic apply: consumed/file/clash checks repeat under the
        # write lock, so a racing confirm loses by name, not raw
        # UNIQUE.
        try:
            imported = self.store.apply_boq_preview(contract_id, preview["id"])
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}")
        return redirect(f"/contracts/{contract_id}?imported={imported}")

    # -- variations -----------------------------------------------------------------
    def create_variation(self, contract_id: int, form: Form) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["العقد غير موجود"], status=404)
        errors = []
        number = _first(form, "number").strip()
        if not number:
            errors.append("رقم أمر التغيير مطلوب — VO number is required")
        approved_raw = _first(form, "approved")
        if approved_raw not in ("yes", "no"):
            errors.append("حدد أمر التغيير معتمد ولا لسه — state whether the VO is approved")
        approval_date = _first(form, "approval_date").strip()
        approval_ref = _first(form, "approval_ref").strip()
        instruction_date = _first(form, "instruction_date").strip()
        title = _first(form, "title").strip()
        if len(title) > MAX_TITLE_CHARS:
            errors.append(
                f"عنوان أمر التغيير {len(title)} حرف، فوق حد "
                f"{MAX_TITLE_CHARS} حرف — variation order title is "
                f"{len(title)} characters, over the {MAX_TITLE_CHARS}-"
                "character limit; shorten it, nothing was recorded"
            )
        duplicate_vo = next(
            (
                v
                for v in self.store.list_variations(contract_id)
                if number and identity_key(v["number"]) == identity_key(number)
            ),
            None,
        )
        if duplicate_vo:
            errors.append(
                f"أمر تغيير برقم {duplicate_vo['number']} موجود أصلًا — "
                f"a variation with this number already exists (a "
                "withdrawn VO keeps its number reserved); amend it or "
                "record the correction under a new number instead of "
                "recording the same number twice"
            )
        if approved_raw == "yes" and (not approval_date or not approval_ref):
            errors.append(
                "أمر التغيير المعتمد محتاج تاريخ الاعتماد ومرجعه — "
                "an approved VO needs its approval date and reference "
                "before it enters the money"
            )
        if approval_date:
            try:
                approval_date = importing.parse_date(approval_date, "approval date")
            except ValueError as exc:
                errors.append(str(exc))
        if instruction_date:
            try:
                instruction_date = importing.parse_date(instruction_date, "instruction date")
            except ValueError as exc:
                errors.append(str(exc))
        existing: dict[Any, Any] = {}
        for item in self.store.list_items(contract_id):
            key = identity_key(item["code"])
            if key in existing and (existing[key] is None or existing[key]["code"] != item["code"]):
                existing[key] = None  # legacy split: ambiguous, refuse
            else:
                existing.setdefault(key, item)
        lines = []
        seen_codes: dict[Any, Any] = {}
        for offset, raw_line in enumerate(_first(form, "lines").splitlines(), start=1):
            if not raw_line.strip():
                continue
            parts = [p.strip() for p in next(csv.reader([raw_line]))]
            if len(parts) < 4:
                errors.append(f"سطر {offset}: الصيغة code, description, unit, qty_delta, rate")
                continue
            code, description, unit, qty_raw = parts[:4]
            code_key = identity_key(code)
            if code_key in seen_codes:
                errors.append(
                    f"سطر {offset}: البند {code} مكرر في أمر التغيير "
                    f"(أول مرة سطر {seen_codes[code_key]}) — اجمعهم في سطر "
                    f"واحد بكمية وفئة واحدة؛ line {offset}: item {code} "
                    f"is repeated in this variation order (first on line "
                    f"{seen_codes[code_key]}); combine them into one line so "
                    "the total quantity and rate are unambiguous"
                )
                continue
            seen_codes[code_key] = offset
            rate_raw = parts[4] if len(parts) > 4 else ""
            try:
                qty_delta = parse_decimal(qty_raw, f"line {offset} qty_delta")
            except ValueError as exc:
                errors.append(str(exc))
                continue
            rate = None
            if rate_raw:
                try:
                    rate = parse_decimal(rate_raw, f"line {offset} rate")
                except ValueError as exc:
                    errors.append(str(exc))
                    continue
            if rate is not None and rate < 0:
                errors.append(f"سطر {offset}: فئة سالبة {rate}")
            existing_item = existing.get(code_key)
            if code_key in existing and existing_item is None:
                errors.append(
                    f"سطر {offset}: كود البند {code} غامض — العقد فيه "
                    "بنود مقسومة بصيغ مختلفة لنفس الكود؛ صلّحها الأول، "
                    f"line {offset}: item code {code} is ambiguous on "
                    "this contract; nothing was recorded"
                )
            elif existing_item:
                code = existing_item["code"]
                question = full_qty_rate_change_question(existing_item, qty_delta, rate)
                if question and _first(form, "confirm_full_qty_rate_change") != "1":
                    errors.append(question)
                if Decimal(existing_item["boq_qty"]) + qty_delta < 0:
                    errors.append(f"سطر {offset}: كمية البند {code} بعد أمر التغيير هتبقى سالبة")
            else:
                if not description or not unit:
                    errors.append(f"سطر {offset}: بند جديد {code!r} محتاج بيان ووحدة")
                if rate is None:
                    errors.append(f"سطر {offset}: بند جديد {code!r} محتاج فئة")
                if qty_delta <= 0:
                    errors.append(f"سطر {offset}: كمية البند الجديد لازم تكون موجبة")
            lines.append({"code": code, "description": description, "unit": unit, "qty_delta": qty_delta, "rate": rate})
        if not lines and not errors:
            errors.append("أمر التغيير من غير بنود — a VO needs at least one line")
        if errors:
            return error_page(errors, f"/contracts/{contract_id}")
        try:
            self.store.create_variation(
                contract_id,
                number,
                title,
                approved_raw == "yes",
                approval_date,
                approval_ref,
                lines,
                confirm_sanity=_first(form, "confirm_sanity") == "1",
                vo_resolution=_first(form, "vo_resolution") or None,
                instruction_date=instruction_date,
            )
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}")
        self.store.audit(contract_id, "variation_recorded", f"{number} approved={approved_raw == 'yes'}")
        return redirect(f"/contracts/{contract_id}?vo=1")

    def approve_variation(self, vo_id: int, form: Form) -> Response:
        vo = self.store.get_variation(vo_id)
        if not vo:
            return error_page(["أمر التغيير غير موجود"], status=404)
        approval_date = _first(form, "approval_date").strip()
        approval_ref = _first(form, "approval_ref").strip()
        errors = []
        if not approval_date or not approval_ref:
            errors.append(
                "تسجيل الاعتماد محتاج تاريخ الاعتماد ومرجعه — recording approval needs the approval date and reference"
            )
        if approval_date:
            try:
                approval_date = importing.parse_date(approval_date, "approval date")
            except ValueError as exc:
                errors.append(str(exc))
        if errors:
            return error_page(errors, f"/contracts/{vo['contract_id']}")
        try:
            self.store.approve_variation(
                vo_id,
                approval_date,
                approval_ref,
                confirm_sanity=_first(form, "confirm_sanity") == "1",
                vo_resolution=_first(form, "vo_resolution") or None,
            )
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{vo['contract_id']}")
        self.store.audit(vo["contract_id"], "variation_approved", f"{vo['number']} {approval_date} {approval_ref}")
        return redirect(f"/contracts/{vo['contract_id']}?vo=1")

    # -- claim creation ---------------------------------------------------------------
