"""Parsing claim quantities, delay figures, and scalar form fields."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from .. import importing
from ..domain import delay_damages_cap, delay_damages_rate_per_day
from ..field_names import noncanonical_numbered_field_error, numbered_field
from ..money import ZERO, Rounding, fmt, fmt_plain, parse_optional_decimal
from ..store_contracts import reason_too_long
from .common import Form, PageHost, Row, _first


class ClaimScalarsMixin(PageHost):
    def _parse_quantities(
        self, contract: Row, form: Form, before_number: int | None = None
    ) -> tuple[dict[int, Decimal], list[str]]:
        """Return ({item_id: cum_qty}, errors) from current/cumulative inputs."""
        _, per_item = self.store.previous_position(contract["id"], before_number=before_number)
        quantities = {}
        errors = []
        items = self.store.list_items(contract["id"])
        known_ids = {str(item["id"]) for item in items}
        # A quantity field for an item that is not on this contract
        # (current_99999=7), or under a noncanonical spelling of a
        # real one (current_01, current_١), must never vanish
        # silently: the entered quantity is refused by name, nothing
        # is saved.  A blank such field entered nothing, so it stays
        # harmless.  Ids compare as text, so a 5000-digit field is
        # refused by name instead of crashing int() conversion.
        for field in sorted(form):
            parsed = numbered_field(field, ("current", "cum"))
            if parsed is None:
                continue
            entered = _first(form, field).strip()
            spelling_error = noncanonical_numbered_field_error(field, entered, ("current", "cum"), "quantity")
            if spelling_error:
                errors.append(spelling_error)
                continue
            if not entered or parsed[1] in known_ids:
                continue
            errors.append(
                f"خانة {field} فيها كمية {entered} لبند "
                f"{parsed[1]}، والبند ده مش موجود في العقد ده "
                f"— quantity field {field}={entered} names item "
                f"{parsed[1]}, which does not exist on this "
                f"contract; the quantity would vanish unnamed. "
                f"Nothing was saved."
            )
        for item in items:
            prev_qty = per_item.get(item["code"], {}).get("cum_qty", ZERO)
            try:
                current = parse_optional_decimal(
                    _first(form, f"current_{item['id']}"), f"item {item['code']} current qty"
                )
                cum = parse_optional_decimal(_first(form, f"cum_{item['id']}"), f"item {item['code']} cumulative qty")
            except ValueError as exc:
                errors.append(str(exc))
                continue
            if current is not None and cum is not None:
                if prev_qty + current != cum:
                    errors.append(
                        f"بند {item['code']}: السابق المعتمد {prev_qty} + "
                        f"الحالي {current} لا يساوي التراكمي المكتوب {cum}"
                    )
                    continue
            elif current is not None:
                cum = prev_qty + current
            elif cum is None:
                # Blank is unentered, not "no work": the draft stays
                # visibly incomplete and submission asks for explicit
                # quantities or a no-work confirmation naming the items.
                continue
            if cum < 0:
                errors.append(f"بند {item['code']}: كمية تراكمية سالبة {cum}")
                continue
            quantities[item["id"]] = cum
        return quantities, errors

    def _previous_delay(
        self, contract_id: int, before_number: int | None = None, supersedes_id: int | None = None
    ) -> tuple[Decimal, Decimal]:
        """Previous certified cumulative delay days + damages deducted.

        A corrected version stands in place of the claim it supersedes,
        so its baseline is that original's certified cumulative: lowering
        it is a correction of certified figures, not a fresh start.
        """
        if supersedes_id:
            original = self.store.get_claim(supersedes_id)
            if original:
                snapshot = self._snapshot(original, "certified")
                ld = Decimal(snapshot["summary"]["ld_deducted_cum"]) if snapshot else ZERO
                return Decimal(original["delay_days_cumulative"]), ld
        claim, snapshot = self.store.last_certified(contract_id, before_number=before_number)
        if not claim:
            return ZERO, ZERO
        return (Decimal(claim["delay_days_cumulative"]), Decimal(snapshot["summary"]["ld_deducted_cum"]))

    def _ld_target(self, contract: Row, days: Decimal, revised: Decimal | None = None) -> Decimal:
        rnd = Rounding(contract["rounding_rule"])
        if revised is None:
            revised = self.store.revised_contract_value(contract)
        rate = delay_damages_rate_per_day(contract, revised)
        cap = delay_damages_cap(contract, revised)
        raw = rnd.money(Decimal(days) * rate)
        return min(raw, rnd.money(cap)) if cap is not None else raw

    def _delay_decrease_errors(
        self,
        contract: Row,
        delay: Decimal | None,
        reason: str,
        prev_days: Decimal,
        prev_ld: Decimal,
        revised: Decimal | None = None,
    ) -> list[str]:
        """B9: cumulative delay days dropping refunds deducted damages.

        That is a correction (e.g. an approved EOT), never a silent
        entry: without a written reason it is refused, naming the
        previous certified days and the money effect, and nothing is
        saved.  Carrying the previous days forward, or delay accruing
        upward, needs no reason.
        """
        if delay is None or delay >= prev_days or reason:
            return []
        effect = self._ld_target(contract, delay, revised) - prev_ld
        refund = -effect
        return [
            f"أيام التأخير التراكمية السابق المعتمد {fmt_plain(prev_days)} "
            f"يوم، والمكتوب {fmt_plain(delay)} يوم — النقص ده تصحيح "
            f"بيرجّع {fmt(refund)} {contract['currency']} من غرامة "
            f"اتخصمت واعتمدت قبل كده (أثره على هذا المستخلص "
            f"{fmt(effect)}). اكتب سبب التصحيح (مدّ معتمد EOT مثلًا) "
            f"في خانة سبب تصحيح أيام التأخير، أو اكتب "
            f"{fmt_plain(prev_days)} زي السابق المعتمد. Cumulative delay "
            f"days drop from the previous certified "
            f"{fmt_plain(prev_days)} to {fmt_plain(delay)}, refunding "
            f"{fmt(refund)} {contract['currency']} of damages already "
            f"deducted; a written correction reason is required. "
            f"Nothing was saved."
        ]

    def _claim_delay_errors(self, claim: Row, contract: Row, revised: Decimal | None = None) -> list[str]:
        prev_days, prev_ld = self._previous_delay(
            claim["contract_id"], before_number=claim["number"], supersedes_id=claim.get("supersedes_id")
        )
        return self._delay_decrease_errors(
            contract,
            Decimal(claim["delay_days_cumulative"]),
            (claim.get("delay_days_reason") or "").strip(),
            prev_days,
            prev_ld,
            revised=revised,
        )

    def _parse_claim_scalars(
        self, form: Form, contract: Row | None = None, previous_delay: tuple[Decimal, Decimal] | None = None
    ) -> tuple[dict[str, Any], list[str]]:
        errors = []
        values: dict[str, Any] = {}
        manual_only = (
            ("retention_release", "صرف المحتجز", (contract or {}).get("retention_release_mode") == "manual"),
            ("advance_recovery", "استرداد الدفعة", (contract or {}).get("advance_recovery_method") == "manual"),
        )
        for name, label, is_manual in manual_only:
            try:
                value = parse_optional_decimal(_first(form, name), label)
            except ValueError as exc:
                errors.append(str(exc))
                continue
            if value is None:
                if is_manual:
                    errors.append(f"{label} مطلوب — اكتب 0 لو مفيش ({name})")
                else:
                    # Manual-only field on a non-manual contract:
                    # blank submits as no manual amount.
                    values[name] = ZERO
                continue
            if value < 0:
                errors.append(f"{label} لا يكون سالبًا")
                continue
            values[name] = value
        is_final_raw = _first(form, "is_final")
        if is_final_raw not in ("yes", "no", "retention_release"):
            errors.append("حدد نوع المستخلص — state interim, final, or retention release")
        values["is_final"] = {"yes": True, "no": False, "retention_release": "retention_release"}.get(
            is_final_raw, False
        )
        # Completion certificate date (CP-35): recorded on the claim,
        # shown on the final pack, and delay days are derived from it
        # against the contract completion date.  The user may still
        # correct the derived days, with a written reason.
        cert_date = _first(form, "completion_certificate_date").strip()
        if cert_date:
            try:
                cert_date = importing.parse_date(cert_date, "completion certificate date")
            except ValueError as exc:
                errors.append(str(exc))
                cert_date = ""
        if is_final_raw == "yes" and contract and not contract.get("completion_date"):
            errors.append(
                "تاريخ الإتمام التعاقدي مش مسجل في إعدادات العقد — "
                "صحّح الإعدادات قبل المستخلص الختامي عشان أيام "
                "التأخير تتحسب وتتفحص. Contract completion date is "
                "not recorded; correct the settings before the final "
                "claim."
            )
        if is_final_raw == "yes" and not cert_date:
            errors.append(
                "تاريخ شهادة الإتمام مطلوب للمستخلص الختامي — the "
                "completion certificate date is required on the final "
                "claim; delay days are derived from it"
            )
        values["completion_certificate_date"] = cert_date
        derived_days = None
        if cert_date and contract and contract.get("completion_date"):
            from datetime import date

            intended_raw = (
                self.store.revised_completion_date(contract["id"])
                if contract.get("id")
                else contract["completion_date"]
            )
            intended = date.fromisoformat(intended_raw or contract["completion_date"])
            certified = date.fromisoformat(cert_date)
            derived_days = Decimal(max(0, (certified - intended).days))
        values["derived_delay_days"] = derived_days
        derived_early_days = None
        if cert_date and contract and contract.get("completion_date"):
            derived_early_days = Decimal(max(0, (intended - certified).days))
        values["early_days"] = derived_early_days if derived_early_days is not None else ZERO
        # GCC 52.1: blank bonus settings mean not recorded, not none.
        # An early final claim must not silently lose (or invent) bonus.
        if is_final_raw == "yes" and derived_early_days and contract and not contract.get("bonus_rate_kind"):
            errors.append(
                f"الإتمام بدري {fmt_plain(derived_early_days)} يوم ومكافأة الإنهاء المبكر "
                "مش مسجلة في إعدادات العقد — سجّل المعدل والحد من PCC أو اختر "
                "صراحة مفيش مكافأة قبل المستخلص الختامي. Early completion by "
                f"{fmt_plain(derived_early_days)} days but the early-completion bonus "
                "is not recorded in contract settings; record the PCC bonus rate/cap "
                "or explicitly choose no bonus. Nothing was saved."
            )
        try:
            acceleration = parse_optional_decimal(
                _first(form, "acceleration_days_paid"), "أيام التعجيل المدفوعة acceleration days paid"
            )
        except ValueError as exc:
            errors.append(str(exc))
            acceleration = None
        bonus_active = bool(contract and contract.get("bonus_rate_kind") not in (None, "", "none"))
        if is_final_raw == "yes" and derived_early_days and bonus_active and acceleration is None:
            if not any("acceleration" in e for e in errors):
                errors.append(
                    "أيام التعجيل المدفوعة مطلوبة للمكافأة — اكتب 0 لو مفيش أيام "
                    "تعجيل مدفوعة (acceleration_days_paid is required; GCC 52.1 "
                    "deducts paid acceleration days from early days). Nothing was saved."
                )
        if acceleration is not None:
            if acceleration < 0 or acceleration != acceleration.to_integral_value():
                errors.append(
                    "أيام التعجيل المدفوعة عدد صحيح غير سالب — acceleration_days_paid "
                    "must be a whole number, write 0 if none. Nothing was saved."
                )
                acceleration = None
            elif derived_early_days is not None and acceleration > derived_early_days:
                errors.append(
                    f"أيام التعجيل المدفوعة {fmt_plain(acceleration)} أكتر من أيام الإنهاء "
                    f"المبكر {fmt_plain(derived_early_days)} — acceleration_days_paid "
                    f"{fmt_plain(acceleration)} exceeds early days {fmt_plain(derived_early_days)}. "
                    "Nothing was saved."
                )
                acceleration = None
        values["acceleration_days_paid"] = acceleration
        reason = _first(form, "delay_days_reason").strip()
        values["delay_days_reason"] = reason
        try:
            delay = parse_optional_decimal(_first(form, "delay_days"), "أيام التأخير")
        except ValueError as exc:
            errors.append(str(exc))
            delay = None
        if delay is not None and delay < 0:
            errors.append("أيام التأخير لا تكون سالبة")
            delay = None
        # Sanity bound only: 999999 days is ~2,737 years,
        # a typing error, not a delay the program may silently store
        # even though the damages cap hides it in the money.  The
        # bound is named and corrected on the same screen, as the
        # payment-due and defects bounds in the contract settings.
        if delay is not None and delay > 36500:
            errors.append(
                f"أيام التأخير {fmt_plain(delay)} يوم فوق حد 36500 يوم "
                f"(100 سنة) — delay_days {fmt_plain(delay)} is above the "
                f"36500-day maximum; check for extra digits. "
                f"Nothing was saved."
            )
            delay = None
        if delay is None and not any("أيام التأخير" in e for e in errors):
            if derived_days is not None:
                delay = derived_days
            else:
                errors.append(
                    "أيام التأخير مطلوبة — اكتب 0 لو مفيش تأخير، أو "
                    "سجّل تاريخ شهادة الإتمام وسيحسبها البرنامج منه "
                    "(delay_days)"
                )
        if delay is not None and derived_days is not None and delay != derived_days and not reason:
            errors.append(
                f"أيام التأخير المكتوبة {delay} مختلفة عن المحسوبة من "
                f"شهادة الإتمام {derived_days} يوم — اكتب سبب التصحيح "
                "(مدّ معتمد مثلًا) في خانة سبب تصحيح أيام التأخير"
            )
        if contract is not None and previous_delay is not None:
            prev_days, prev_ld = previous_delay
            errors += self._delay_decrease_errors(contract, delay, reason, prev_days, prev_ld)
            values["delay_days_previous_cumulative"] = prev_days
        values["delay_days"] = delay if delay is not None else ZERO
        try:
            price_manual = parse_optional_decimal(_first(form, "price_adjustment_manual"), "مبلغ فروق أسعار/تصحيح مؤشر")
        except ValueError as exc:
            errors.append(str(exc))
            price_manual = None
        values["price_adjustment_manual"] = price_manual if price_manual is not None else ZERO
        values["price_adjustment_reason"] = _first(form, "price_adjustment_reason").strip()
        too_long = reason_too_long("price-adjustment reason", values["price_adjustment_reason"])
        if too_long:
            errors.append(too_long)
        if values["price_adjustment_manual"] and not values["price_adjustment_reason"]:
            errors.append(
                "سبب مبلغ فروق الأسعار/تصحيح المؤشر مطلوب — a manual price-adjustment amount needs a written reason"
            )
        return values, errors
