"""Subcontractor record pages and creation."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from .. import importing
from ..money import ROUNDING_RULES, ZERO, Rounding, fmt, fmt_plain, fmt_qty, parse_decimal
from .common import PageHost, _first, _select, error_page, esc, page, redirect


class SubcontractorRecordsMixin(PageHost):
    def subcontractors_page(self, contract_id: int, query: dict[str, str]) -> tuple[int, str, bytes, dict[str, str]]:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found; nothing was saved"], status=404)
        as_of = (query.get("as_of") or "").strip()
        if as_of:
            try:
                as_of = importing.parse_date(as_of, "as_of")
            except ValueError as exc:
                return error_page([str(exc)], f"/contracts/{contract_id}/subcontractors")
        subs = self.store.list_subcontracts(contract_id)
        rows = "".join(
            f"<tr><td><a href='/subcontractors/{s['id']}'>{esc(s['code'])}</a></td>"
            f"<td>{esc(s['name_ar'])} {esc(s['name_en'])}</td>"
            f"<td>{esc(s['currency'])}</td><td>{esc(s['negative_net_rule'])}</td></tr>"
            for s in subs
        )
        fields = [
            ("code", "Subcontract code"),
            ("name_ar", "Name (Arabic)"),
            ("name_en", "Name English"),
            ("scope_ar", "Scope (Arabic)"),
            ("scope_en", "Scope English"),
            ("currency", "Currency"),
            ("due_days", "Due days"),
            ("retention_pct", "Retention %"),
            ("retention_release", "Retention release"),
            ("advance_amount", "Advance amount (0.00 = none)"),
            ("advance_recovery_pct", "Advance recovery %"),
            ("interest_basis", "Interest basis / not agreed"),
            ("delay_damages", "Delay damages / none"),
            ("tax_withholding", "Tax withholding / none"),
            ("tax_pct", "Tax % of certified (0 = none)"),
            ("stated_price", "Stated price"),
            ("completion_date", "Completion date"),
            ("defects_end_date", "Defects end date"),
        ]
        inputs = "".join(
            f"<div><label>{esc(label)} *</label><input name='{name}' required></div>" for name, label in fields
        )
        body = f"""
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<h1>Subcontractors</h1>
<form method='get'><label>As of</label>
<input name='as_of' value='{esc(as_of)}'><button>Show</button></form>
{self._allocation_warnings(contract_id)}
{self._sub_totals_block(contract_id, as_of)}
<table><tr><th>Code</th><th>Name</th><th>Currency</th><th>Negative net rule</th></tr>{rows}</table>
<div class='card'><h2>New subcontract</h2>
<p><small>Every setting comes from the signed subcontract; there is no hidden
default. FAR 52.232-27(c)-(h) and 52.232-5(b)-(c) apply to FAR contracts; the
SPD is silent on subcontracting, so the terms are settings named by their
owner. https://www.acquisition.gov/far/52.232-27</small></p>
<form method='post' action='/contracts/{contract_id}/subcontractors'>
<div class='grid'>{inputs}
<div><label>Due rule *</label>
{_select("due_rule", [("after_certification", "days after sub-claim certification"), ("after_main_receipt", "days after main payment received")])}</div>
<div><label>Rounding *</label>
{_select("rounding_rule", list(ROUNDING_RULES.items()))}</div>
<div><label>Negative net *</label>
{_select("negative_net_rule", [("carry_forward_excess", "carry forward excess"), ("negative_payable", "negative payable"), ("refuse_certification", "refuse certification")])}</div>
<div><label>Overpayment rule (owner chooses; unchosen refuses correction below paid)</label>
{_select("overpayment_rule", [("", "— not chosen —"), ("offset_next_claim", "offset next claim"), ("recoverable_due", "recoverable due"), ("refuse_below_paid", "refuse below paid")])}</div>
</div><button>Create</button></form></div>"""
        return page("Subcontractors", body)

    def create_subcontractor(self, contract_id: int, form: dict[str, Any]) -> tuple[int, str, bytes, dict[str, str]]:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found; nothing was saved"], status=404)
        fields: dict[str, Any] = {}
        errors: list[str] = []
        for name in (
            "code",
            "name_ar",
            "name_en",
            "scope_ar",
            "scope_en",
            "currency",
            "due_rule",
            "retention_release",
            "rounding_rule",
            "interest_basis",
            "delay_damages",
            "tax_withholding",
            "completion_date",
            "defects_end_date",
            "negative_net_rule",
        ):
            fields[name] = _first(form, name).strip()
            if not fields[name]:
                errors.append(f"{name} required, never assumed")
        for name in (
            "due_days",
            "retention_pct",
            "advance_amount",
            "advance_recovery_pct",
            "stated_price",
            "tax_pct",
        ):
            try:
                fields[name] = parse_decimal(_first(form, name), name)
            except ValueError as exc:
                errors.append(str(exc))
        if fields.get("due_rule") not in ("after_certification", "after_main_receipt"):
            errors.append("due_rule: choose the named due rule")
        if fields.get("negative_net_rule") not in ("carry_forward_excess", "negative_payable", "refuse_certification"):
            errors.append("negative_net_rule: owner must choose")
        fields["overpayment_rule"] = _first(form, "overpayment_rule").strip()
        if fields["overpayment_rule"] not in ("", "offset_next_claim", "recoverable_due", "refuse_below_paid"):
            errors.append("overpayment_rule: owner must choose a named rule")
        if fields.get("rounding_rule") not in ROUNDING_RULES:
            errors.append("rounding_rule: choose a named rounding rule")
        for name in ("retention_pct", "advance_recovery_pct", "tax_pct"):
            if isinstance(fields.get(name), Decimal) and not (ZERO <= fields[name] <= Decimal("100")):
                errors.append(f"{name} must be between 0 and 100")
        if isinstance(fields.get("due_days"), Decimal) and (
            fields["due_days"] < 0 or fields["due_days"] != fields["due_days"].to_integral_value()
        ):
            errors.append("due_days must be a whole number of days, 0 or more")
        for name in ("advance_amount", "stated_price"):
            if isinstance(fields.get(name), Decimal) and fields[name] < 0:
                errors.append(f"{name} cannot be negative")
        parsed_dates: dict[str, str] = {}
        for name in ("completion_date", "defects_end_date"):
            try:
                fields[name] = importing.parse_date(fields[name], name)
                parsed_dates[name] = fields[name]
            except ValueError as exc:
                errors.append(str(exc))
        if len(parsed_dates) == 2 and parsed_dates["defects_end_date"] < parsed_dates["completion_date"]:
            errors.append(
                f"defects_end_date {parsed_dates['defects_end_date']} is before "
                f"completion_date {parsed_dates['completion_date']}; the defects "
                "period cannot end before completion. Nothing was saved"
            )
        fields["delay_damages_amount"] = ZERO
        contract = self.store.get_contract(contract_id)
        if contract and "FAR" in (contract.get("rule_set") or ""):
            if fields.get("due_rule") != "after_main_receipt" or fields.get("due_days") != Decimal("7"):
                errors.append(
                    "FAR 52.232-27(c): subcontractor payment is due "
                    "7 days after Government payment; due_rule must be "
                    "after_main_receipt with due_days 7 on a FAR contract"
                )
        if errors:
            return error_page(errors, f"/contracts/{contract_id}/subcontractors")
        try:
            sub_id = self.store.create_subcontract(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/subcontractors")
        self.store.audit(contract_id, "subcontract_created", fields["code"])
        return redirect(f"/subcontractors/{sub_id}")

    def subcontractor_page(self, sub_id: int, query: dict[str, str]) -> tuple[int, str, bytes, dict[str, str]]:
        sub = self.store.get_subcontract(sub_id)
        if not sub:
            return error_page(["subcontract not found; nothing was saved"], status=404)
        items = self.store.list_sub_items(sub_id)
        claims = self.store.list_sub_claims(sub_id)
        item_rows = "".join(
            f"<tr><td class='code'>{esc(i['code'])}</td><td>{esc(i['description_ar'])} "
            f"{esc(i['description_en'])}</td><td>{esc(i['unit'])}</td>"
            f"<td class='num'>{fmt_qty(i['contract_qty'])}</td>"
            f"<td class='num'>{fmt(i['rate'])}</td>"
            f"<td>{esc(i['main_item_code'])}</td></tr>"
            for i in items
        )
        claim_rows = "".join(
            f"<tr><td><a href='/subclaims/{c['id']}'>Sub-claim {c['number']}"
            f"{' version ' + str(c['version']) if c['version'] > 1 else ''}</a></td>"
            f"<td>{esc(c['period_from'])} ← {esc(c['period_to'])}</td>"
            f"<td>{esc(c['status'])}</td></tr>"
            for c in claims
        )
        body = f"""
<p><a href='/contracts/{sub["contract_id"]}/subcontractors'>← Subcontractors</a></p>
<h1>{esc(sub["code"])} — {esc(sub["name_ar"])} {esc(sub["name_en"])}</h1>
<div class='card'><p>Scope {esc(sub["scope_ar"])} {esc(sub["scope_en"])} |
Currency {esc(sub["currency"])} | Due {esc(sub["due_rule"])}
{esc(fmt_plain(sub["due_days"]))} days | Retention {esc(fmt_plain(sub["retention_pct"]))}% |
Advance {fmt(sub["advance_amount"])} Recovery {esc(fmt_plain(sub["advance_recovery_pct"]))}% |
Negative net: {esc(sub["negative_net_rule"])}<br>
<small>{esc(Rounding(sub["rounding_rule"]).label)}</small></p></div>
<h2>Items</h2><table><tr><th>Code</th><th>Description</th><th>Unit</th>
<th>Quantity</th><th>Rate</th><th>Main item</th></tr>{item_rows}</table>
<div class='card'><h2>New item</h2>
<form method='post' action='/subcontractors/{sub_id}/items'><div class='grid'>
<div><label>Code *</label><input name='code' required></div>
<div><label>Description (Arabic) *</label><input name='description_ar' required></div>
<div><label>Description *</label><input name='description_en' required></div>
<div><label>Unit *</label><input name='unit' required></div>
<div><label>Contract quantity *</label><input name='contract_qty' required></div>
<div><label>Rate *</label><input name='rate' required></div>
<div><label>Main BOQ item *</label>
<input name='main_item_code' required></div></div>
<button>Add item</button></form></div>
<h2>Sub-claims</h2>
<table><tr><th>Sub-claim</th><th>Period</th><th>Status</th></tr>{claim_rows}</table>
<div class='card'><h2>New sub-claim</h2>
<form method='post' action='/subcontractors/{sub_id}/claims'>
<label>From *</label><input name='period_from' required>
<label>To *</label><input name='period_to' required>
<button>Create draft</button></form></div>"""
        return page(sub["code"], body)

    def delete_subcontractor(self, sub_id: int) -> tuple[int, str, bytes, dict[str, str]]:
        sub = self.store.get_subcontract(sub_id)
        if not sub:
            return error_page(["record not found; nothing was saved"], status=404)
        if self.store.list_sub_claims(sub_id):
            return error_page(
                ["subcontract with sub-claims cannot be deleted"],
                f"/subcontractors/{sub_id}",
            )
        self.store.delete_subcontract(sub_id)
        return redirect(f"/contracts/{sub['contract_id']}/subcontractors")
