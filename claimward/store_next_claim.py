"""Next-claim forecast: measured work not yet certified.

The engineer often needs next month's expected gross before the
consultant certifies anything.  The basis is already recorded:
the latest draft or submitted claim carries cumulative measured
quantities per BOQ item, the last certified claim carries the
certified cumulative quantity and amount per item, and the
materials register carries the on-site position.  Measured but
uncertified work is the difference, item by item; the materials
part is the current on-site position minus the position already
certified, so installed material leaving the register lowers the
forecast instead of being counted twice.  How much of that the
consultant will certify is the user's judgement: the expected
certification percentage is entered by the user on every use,
never defaulted here.  The forecast is gross, before retention,
advance recovery and damages, and says so.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .domain import cumulative_line_amount
from .money import ZERO, Rounding, parse_decimal

if TYPE_CHECKING:
    from .store import Store


def _expected_pct(raw: str) -> Decimal:
    text = str(raw or "").strip()
    if not text:
        raise ValueError(
            "expected_pct is required: enter the percentage of the "
            "forecast you expect the consultant to certify — refused, "
            "no percentage is assumed"
        )
    pct = parse_decimal(text, "expected_pct")
    if pct <= ZERO or pct > Decimal("100"):
        raise ValueError(f"expected_pct {pct} must be above 0 and at most 100 — refused")
    return pct


def _next_claim_forecast(self: Store, contract_id: int, expected_pct: str) -> dict[str, Any]:
    pct = _expected_pct(expected_pct)
    contract = self.get_contract(contract_id)
    if not contract:
        raise ValueError("contract not found — nothing forecast")
    rnd = Rounding(contract["rounding_rule"])
    previous, per_item = self.previous_position(contract_id)
    mismatch_errors = self.legacy_mismatch_errors(contract_id)
    if mismatch_errors:
        raise ValueError(mismatch_errors[0])
    open_claims = [c for c in self.list_claims(contract_id) if c["status"] in ("draft", "submitted")]
    open_claim = open_claims[-1] if open_claims else None
    quantities = self.claim_quantities(open_claim["id"]) if open_claim else {}
    lines: list[dict[str, Any]] = []
    certified_work = ZERO
    measured_work = ZERO
    for item in self.list_items(contract_id):
        certified = per_item.get(item["code"], {})
        certified_qty = Decimal(certified.get("cum_qty", ZERO))
        certified_amount = rnd.money(Decimal(certified.get("cum_amount", ZERO)))
        measured_qty = quantities.get(item["id"], certified_qty)
        decision = None
        prev_parts = certified.get("rate_parts") or []
        if prev_parts and Decimal(item["rate"]) != prev_parts[-1]["rate"]:
            decision = self.rate_change_decision(
                contract_id, item["code"], prev_parts[-1]["rate"], Decimal(item["rate"])
            )
        measured_amount = cumulative_line_amount(
            rnd,
            {
                "code": item["code"],
                "rate": Decimal(item["rate"]),
                "prev_cum_qty": certified_qty,
                "cum_qty": measured_qty,
                "prev_rate_parts": prev_parts,
                "rate_change_includes_certified": bool(decision and decision["includes_certified"]),
                "rate_change_label": decision["label"] if decision else "",
            },
        )
        lines.append(
            {
                "code": item["code"],
                "description": item["description"],
                "unit": item["unit"],
                "rate": Decimal(item["rate"]),
                "certified_qty": certified_qty,
                "certified_amount": certified_amount,
                "measured_qty": measured_qty,
                "measured_amount": rnd.money(measured_amount),
                "uncertified_amount": rnd.money(measured_amount - certified_amount),
            }
        )
        certified_work += certified_amount
        measured_work += measured_amount
    certified_work = rnd.money(certified_work)
    measured_work = rnd.money(measured_work)
    uncertified_work = rnd.money(measured_work - certified_work)
    materials_now = Decimal(self.materials_totals(contract_id)["claim_cum"])
    materials_certified = Decimal(previous.get("materials_on_site_cum") or ZERO)
    materials_delta = rnd.money(materials_now - materials_certified)
    forecast_gross = rnd.money(uncertified_work + materials_delta)
    expected = rnd.money(forecast_gross * pct / Decimal("100"))
    return {
        "contract_id": contract_id,
        "currency": contract["currency"],
        "expected_pct": pct,
        "open_claim_number": open_claim["number"] if open_claim else None,
        "open_claim_status": open_claim["status"] if open_claim else None,
        "lines": lines,
        "certified_work_cum": certified_work,
        "measured_work_cum": measured_work,
        "uncertified_work": uncertified_work,
        "materials_on_site_cum": rnd.money(materials_now),
        "materials_certified_cum": rnd.money(materials_certified),
        "materials_delta": materials_delta,
        "forecast_gross": forecast_gross,
        "expected_certified_gross": expected,
        "remaining_after_expected": rnd.money(forecast_gross - expected),
    }
