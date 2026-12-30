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
            return error_page(["Contract not found"], status=404)
        if contract.get("archived"):
            return error_page(
                [
                    "Contract is archived"
                    f" ({contract.get('archive_reason') or ''}); unarchive "
                    "it from the contract page first. Nothing was saved.",
                    "0 imported — nothing was imported",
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
                    f"BOQ import after {named} — BOQ import refused: "
                    f"{named} already stand(s) on this contract, so new "
                    "items are new scope and enter the money only "
                    "through an approved variation order with its "
                    "number, approval date and reference; record a VO "
                    "instead",
                    "0 imported — nothing was imported",
                ],
                f"/contracts/{contract_id}",
            )
        filename, data = files.get("boq_file", ("", b""))
        if not filename:
            return error_page(["Choose a BOQ file", "0 imported — nothing was imported"], f"/contracts/{contract_id}")
        encoding = _first(form or {}, "encoding")
        if not filename.lower().endswith(".xlsx") and encoding not in importing.ENCODINGS:
            return error_page(
                [
                    "Choose the file encoding explicitly: UTF-8 or Windows-1256",
                    "0 imported — nothing was imported",
                ],
                f"/contracts/{contract_id}",
            )
        sha256 = importing.file_hash(data)
        already = self.store.file_already_imported(contract_id, "boq", sha256)
        if already:
            return error_page(
                [
                    f"This file was already imported ({already['filename']}) — "
                    "this exact file was already imported; importing it "
                    "again would double the BOQ, so it is rejected and "
                    "totals do not change",
                    "0 imported — nothing new was imported",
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
            return error_page([str(exc), "0 imported — nothing was imported"], f"/contracts/{contract_id}")
        rnd = Rounding(contract["rounding_rule"])
        total = rnd.total([rnd.line_amount(r["qty"], r["rate"]) for r in rows])
        delimiter_label = delimiter_text(filename, info)
        error_block = ""
        if errors:
            items = "".join(f"<li>Row {e['row']}: {esc(e['message'])}</li>" for e in errors)
            error_block = f"""
<div class='err'><strong>The file has {len(errors)} error(s) — 0 imported;
no item was imported.</strong>
<ul>{items}</ul><p>Fix the file and import it again.</p></div>"""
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
                    "value='1' required> I have read the decision required "
                    "above and confirm it</label>"
                )
            confirm = f"""
<form method='post' action='/contracts/{contract_id}/import-boq/confirm'>
<input type='hidden' name='preview_id' value='{preview_id}'>
{ack}
<button type='submit'>Confirm import of {len(rows)} items</button></form>"""
        body = f"""
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<h1>BOQ import preview</h1>
<p>File: {esc(filename)} | encoding: {esc(encoding or "xlsx")} |
delimiter: <code>{esc(delimiter_label)}</code> |
Valid items: {len(rows)} |
{f"blank lines skipped: {info.get('blank_lines')} |" if info.get("blank_lines") else ""}
Total of valid items: <span class='num'>{fmt(total)}</span>
{esc(contract["currency"])} (compare it with the contract value on paper)</p>
{error_block}
<table><tr><th>Row</th><th>Code</th><th>Description</th><th>Unit</th>
<th>Quantity</th><th>Rate</th><th>Value</th></tr>{row_html}</table>
{confirm}"""
        return page("Import preview", body)

    def confirm_boq(self, contract_id: int, form: Form) -> Response:
        preview_id = _first(form, "preview_id")
        preview = self.store.get_preview(int(preview_id)) if preview_id.isdigit() else None
        if not preview or preview["contract_id"] != contract_id:
            return error_page(["Import preview not found"], f"/contracts/{contract_id}")
        decision_only = bool(preview["errors"]) and all(e.get("kind") == "decision" for e in preview["errors"])
        if not preview["rows"] or (preview["errors"] and not (decision_only and _first(form, "acknowledge") == "1")):
            return error_page(
                ["This preview has errors or a decision that has not been confirmed yet — 0 imported."],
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
            return error_page(["Contract not found"], status=404)
        errors = []
        number = _first(form, "number").strip()
        if not number:
            errors.append("VO number is required")
        approved_raw = _first(form, "approved")
        if approved_raw not in ("yes", "no"):
            errors.append("State whether the VO is approved or not yet")
        approval_date = _first(form, "approval_date").strip()
        approval_ref = _first(form, "approval_ref").strip()
        instruction_date = _first(form, "instruction_date").strip()
        title = _first(form, "title").strip()
        if len(title) > MAX_TITLE_CHARS:
            errors.append(
                f"Variation order title is {len(title)} characters, "
                f"over the {MAX_TITLE_CHARS}-character limit; shorten "
                "it, nothing was recorded"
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
                f"A variation order numbered {duplicate_vo['number']} "
                "already exists (a withdrawn VO keeps its number "
                "reserved); amend it or record the correction under a "
                "new number instead of recording the same number twice"
            )
        if approved_raw == "yes" and (not approval_date or not approval_ref):
            errors.append("An approved VO needs its approval date and reference before it enters the money")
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
                errors.append(f"Line {offset}: format is code, description, unit, qty_delta, rate")
                continue
            code, description, unit, qty_raw = parts[:4]
            code_key = identity_key(code)
            if code_key in seen_codes:
                errors.append(
                    f"Line {offset}: item {code} is repeated in this "
                    f"variation order (first on line "
                    f"{seen_codes[code_key]}); combine them into one line "
                    "with one quantity and one rate so the total quantity "
                    "and rate are unambiguous"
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
                errors.append(f"Line {offset}: negative rate {rate}")
            existing_item = existing.get(code_key)
            if code_key in existing and existing_item is None:
                errors.append(
                    f"Line {offset}: item code {code} is ambiguous on "
                    "this contract — it has split items in different "
                    "forms for the same code; fix them first. Nothing "
                    "was recorded"
                )
            elif existing_item:
                code = existing_item["code"]
                question = full_qty_rate_change_question(existing_item, qty_delta, rate)
                if question and _first(form, "confirm_full_qty_rate_change") != "1":
                    errors.append(question)
                if Decimal(existing_item["boq_qty"]) + qty_delta < 0:
                    errors.append(
                        f"Line {offset}: quantity of item {code} after the variation order would become negative"
                    )
            else:
                if not description or not unit:
                    errors.append(f"Line {offset}: new item {code!r} needs a description and a unit")
                if rate is None:
                    errors.append(f"Line {offset}: new item {code!r} needs a rate")
                if qty_delta <= 0:
                    errors.append(f"Line {offset}: quantity of the new item must be positive")
            lines.append({"code": code, "description": description, "unit": unit, "qty_delta": qty_delta, "rate": rate})
        if not lines and not errors:
            errors.append("A VO needs at least one line")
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
            return error_page(["Variation order not found"], status=404)
        approval_date = _first(form, "approval_date").strip()
        approval_ref = _first(form, "approval_ref").strip()
        errors = []
        if not approval_date or not approval_ref:
            errors.append("Recording approval needs the approval date and reference")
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
