"""Contract creation form validation."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from .. import importing
from ..domain import (
    ADVANCE_RECOVERY_METHODS,
    PRICE_ADJUSTMENT_BASES,
    RETENTION_RELEASE_MODES,
    index_month,
    price_factor,
)
from ..money import ROUNDING_RULES, ZERO, parse_optional_decimal
from ..store_contracts import MAX_NAME_CHARS, identity_key
from .common import Form, PageHost, Response, _first, error_page, redirect


class ContractFormMixin(PageHost):
    def create_contract(self, form: Form) -> Response:
        fields, errors = self._validate_contract_form(form)
        if errors:
            return error_page(errors, "/")
        contract_id = self.store.create_contract(fields)
        self.store.audit(contract_id, "contract_created", fields["name"])
        return redirect(f"/contracts/{contract_id}")

    def _validate_contract_form(
        self, form: Form, exclude_contract_id: int | None = None
    ) -> tuple[dict[str, Any], list[str]]:
        errors: list[str] = []
        fields: dict[str, Any] = {}
        for name in (
            "name",
            "project",
            "owner",
            "consultant",
            "engineer",
            "currency",
            "country",
            "rule_set",
            "retention_release_mode",
            "advance_kind",
            "advance_recovery_method",
            "ld_rate_kind",
            "ld_cap_kind",
            "ld_cap_basis",
            "bonus_rate_kind",
            "bonus_cap_kind",
            "bonus_cap_basis",
            "rounding_rule",
            "contract_number",
            "contractor",
            "contractor_address",
            "payee",
            "contact",
            "rerate_mode",
        ):
            fields[name] = _first(form, name).strip()
        for name, _label in (
            ("name", "contract name"),
            ("currency", "currency"),
            ("country", "country"),
            ("rule_set", "contract rule set"),
            ("retention_release_mode", "retention release"),
            ("advance_kind", "advance payment"),
            ("advance_recovery_method", "recovery method"),
            ("ld_rate_kind", "delay damages"),
            ("ld_cap_kind", "damages cap"),
            ("ld_cap_basis", "percentage calculation basis"),
            ("rerate_mode", "rerate rule"),
            ("rounding_rule", "rounding rule"),
        ):
            if not fields[name]:
                errors.append(f"{name} is required; the program does not choose it for you")
        # Contract-name identity: the exact name, a
        # space-padded copy, a zero-width variant or a case variant
        # are one visible name, never two indistinguishable contracts
        # in the portfolio.  Renaming onto another contract's name is
        # refused the same way; keeping its own name saves fine.
        if fields["name"]:
            name_key = identity_key(fields["name"])
            duplicate = next(
                (
                    c
                    for c in self.store.list_contracts()
                    if c["id"] != exclude_contract_id and identity_key(c["name"]) == name_key
                ),
                None,
            )
            if duplicate:
                errors.append(
                    f"contract name "
                    f"'{duplicate['name']}' already exists (contract "
                    f"{duplicate['id']}); two contracts with the same "
                    f"visible name cannot be told apart. Give this "
                    f"contract a distinguishing name. Nothing was saved."
                )
        # Short identity fields past the name limit are a paste
        # accident, not a contract term (owner stored
        # at 100418 characters); every one named at once.
        for field, _label in (
            ("name", "contract name"),
            ("project", "project"),
            ("owner", "owner"),
            ("consultant", "consultant"),
            ("engineer", "engineer"),
            ("contract_number", "contract number"),
            ("contractor", "contractor"),
            ("contractor_address", "contractor address"),
            ("payee", "payee"),
            ("contact", "contact point"),
        ):
            if len(fields[field]) > MAX_NAME_CHARS:
                errors.append(
                    f"{field} is "
                    f"{len(fields[field])} characters, over the "
                    f"{MAX_NAME_CHARS}-character limit; shorten it, "
                    "nothing was saved"
                )
        if fields["rounding_rule"] and fields["rounding_rule"] not in ROUNDING_RULES:
            errors.append("unknown rounding rule")
        if fields["retention_release_mode"] not in RETENTION_RELEASE_MODES and fields["retention_release_mode"]:
            errors.append("unknown retention release mode")
        if fields["advance_recovery_method"] not in ADVANCE_RECOVERY_METHODS and fields["advance_recovery_method"]:
            errors.append("unknown advance recovery method")

        def number(
            name: str, label: str, required: bool, minimum: Decimal | None = None, maximum: Decimal | None = None
        ) -> Decimal | None:
            raw = _first(form, name)
            try:
                value = parse_optional_decimal(raw, label)
            except ValueError as exc:
                errors.append(str(exc))
                return None
            if value is None and required:
                errors.append(f"{name} is required")
            if value is not None and minimum is not None and value < minimum:
                errors.append(f"{name} below minimum {minimum}")
            if value is not None and maximum is not None and value > maximum:
                errors.append(f"{name} above maximum {maximum}; check for extra zeros, nothing was saved")
            return value

        fields["contract_amount"] = number("contract_amount", "contract amount", True, Decimal("0.01"))
        fields["retention_pct"] = number("retention_pct", "retention %", True, ZERO, Decimal("100"))
        fields["advance_value"] = number(
            "advance_value", "advance payment value", fields["advance_kind"] in ("percent", "amount"), ZERO
        )
        if fields["advance_kind"] == "percent" and fields["advance_value"] and fields["advance_value"] > 100:
            errors.append("advance payment percentage must not exceed 100%")
        fields["advance_recovery_value"] = number(
            "advance_recovery_value",
            "recovery value",
            fields["advance_recovery_method"] in ("percent_of_gross", "equal_installments"),
            ZERO,
        )
        fields["ld_rate_value"] = number(
            "ld_rate_value", "delay damages rate", fields["ld_rate_kind"] in ("amount_per_day", "percent_per_day"), ZERO
        )
        fields["ld_cap_value"] = number(
            "ld_cap_value", "delay damages cap", fields["ld_cap_kind"] in ("amount", "percent"), ZERO
        )
        # Early-completion bonus (GCC 52.1): blank means not recorded,
        # never "none" and never copied from delay damages.  Once any
        # part is chosen, rate/cap (and basis for a percent) must all
        # be explicit so a final early claim cannot guess money.
        if fields["bonus_rate_kind"] not in ("", "none", "amount_per_day", "percent_per_day"):
            errors.append("unknown bonus_rate_kind")
        if fields["bonus_cap_kind"] not in ("", "none", "amount", "percent"):
            errors.append("unknown bonus_cap_kind")
        if fields["bonus_cap_basis"] not in ("", "original", "revised"):
            errors.append("unknown bonus_cap_basis")
        bonus_chosen = bool(fields["bonus_rate_kind"] or fields["bonus_cap_kind"] or fields["bonus_cap_basis"])
        if bonus_chosen and not fields["bonus_rate_kind"]:
            errors.append("bonus_rate_kind is required once bonus settings are started")
        if bonus_chosen and not fields["bonus_cap_kind"]:
            errors.append("bonus_cap_kind is required; choose none if the contract has no cap")
        if fields["bonus_rate_kind"] == "none" and fields["bonus_cap_kind"] not in ("", "none"):
            errors.append("bonus cap must be none when bonus_rate_kind is none")
        if (
            "percent" in (fields["bonus_rate_kind"], fields["bonus_cap_kind"])
            or fields["bonus_rate_kind"] == "percent_per_day"
        ) and not fields["bonus_cap_basis"]:
            errors.append("bonus_cap_basis is required; choose original or revised final contract price")
        fields["bonus_rate_value"] = number(
            "bonus_rate_value",
            "early-completion bonus rate",
            fields["bonus_rate_kind"] in ("amount_per_day", "percent_per_day"),
            ZERO,
        )
        fields["bonus_cap_value"] = number(
            "bonus_cap_value", "early-completion bonus cap", fields["bonus_cap_kind"] in ("amount", "percent"), ZERO
        )
        if (
            fields["bonus_rate_kind"] == "percent_per_day"
            and fields["bonus_rate_value"]
            and fields["bonus_rate_value"] > 100
        ):
            errors.append("bonus_rate_value above maximum 100%/day")
        if fields["bonus_cap_kind"] == "percent" and fields["bonus_cap_value"] and fields["bonus_cap_value"] > 100:
            errors.append("bonus_cap_value above maximum 100%")
        for name in ("bonus_rate_kind", "bonus_cap_kind", "bonus_cap_basis"):
            if not fields[name]:
                fields[name] = None
        # Sanity bounds only: a due date or defects end
        # millennia out is a typing error, not a contract term the
        # program may silently store. The bound is named in the
        # refusal and the user corrects it on the same screen.
        # PCC for GCC 38.1 states the defects liability period as an
        # exact number of days; whole months remain only for contracts
        # already recorded that way.  Exactly one is entered: both
        # would leave two different periods on one contract, and
        # neither leaves the release date to guesswork.
        fields["defects_liability_days"] = number(
            "defects_liability_days", "defects liability period (days, PCC 38.1)", False, ZERO, Decimal("18250")
        )
        fields["defects_liability_months"] = number(
            "defects_liability_months", "defects liability period (months)", False, ZERO, Decimal("600")
        )
        if fields["defects_liability_days"] is not None and fields["defects_liability_months"] is not None:
            errors.append(
                "enter the defects liability period once, in exact PCC "
                "days or in whole months, not both; nothing was saved"
            )
        elif fields["defects_liability_days"] is None and fields["defects_liability_months"] is None:
            errors.append(
                "defects liability period "
                "is required, in exact PCC days or whole months; the "
                "program does not choose it for you"
            )
        fields["payment_due_days"] = number(
            "payment_due_days", "payment due after certificate (days)", True, ZERO, Decimal("3650")
        )
        # A percent setting over 100, or a nonzero delay-damages rate
        # too small to ever move the money, is likewise refused by
        # name instead of stored as a silent no-op; explicit zero
        # (or kind "none") stays available.
        if (
            fields["advance_recovery_method"] == "percent_of_gross"
            and fields["advance_recovery_value"]
            and fields["advance_recovery_value"] > 100
        ):
            errors.append("advance_recovery_value above maximum 100%")
        if fields["ld_cap_kind"] == "percent" and fields["ld_cap_value"] and fields["ld_cap_value"] > 100:
            errors.append("ld_cap_value above maximum 100%")
        ld_value = fields["ld_rate_value"]
        if ld_value:
            if fields["ld_rate_kind"] == "percent_per_day" and ld_value > 100:
                errors.append("ld_rate_value above maximum 100%/day")
            smallest = {"amount_per_day": Decimal("0.01"), "percent_per_day": Decimal("0.0001")}.get(
                fields["ld_rate_kind"]
            )
            if smallest is not None and ld_value < smallest:
                errors.append(
                    "ld_rate_value below the smallest "
                    f"effective rate {smallest}; enter 0 or choose "
                    "no delay damages if that is intended"
                )
        for name, _label in (
            ("defects_liability_days", "defects liability period in days"),
            ("defects_liability_months", "defects liability period in months"),
            ("payment_due_days", "payment due"),
        ):
            value = fields[name]
            if value is not None and value != value.to_integral_value():
                errors.append(f"{name} — whole number required")
        if fields["rerate_mode"] not in ("adjustment_decision", "no_adjustment") and fields["rerate_mode"]:
            errors.append("unknown rerate rule")
        rerate_required = fields["rerate_mode"] == "adjustment_decision"
        fields["rerate_qty_threshold_pct"] = number(
            "rerate_qty_threshold_pct", "rerate quantity difference threshold %", rerate_required, ZERO
        )
        fields["rerate_value_threshold_pct"] = number(
            "rerate_value_threshold_pct", "rerate change value threshold %", rerate_required, ZERO
        )
        fiscal_raw = _first(form, "fiscal_year_start_month").strip()
        if fiscal_raw.isdigit() and 1 <= int(fiscal_raw) <= 12:
            fields["fiscal_year_start_month"] = int(fiscal_raw)
        else:
            fields["fiscal_year_start_month"] = None
            errors.append("fiscal_year_start_month (1-12) is required; the program does not assume January")
        # Price adjustment + interest: named settings, nothing assumed.
        basis = _first(form, "price_adjustment_basis").strip()
        fields["price_adjustment_basis"] = basis
        if basis and basis not in PRICE_ADJUSTMENT_BASES:
            errors.append("unknown price adjustment basis")
        fields["price_fixed_a"] = number(
            "price_fixed_a", "fixed coefficient A", basis == "spd-gcc49-formula", ZERO, Decimal("1")
        )
        fields["price_retention_base"] = _first(form, "price_retention_base").strip()
        if basis == "spd-gcc49-formula" and fields["price_retention_base"] not in ("adjusted_certified", "unadjusted"):
            errors.append("retention base required with the GCC 49 formula")
        price_inputs = []
        for lineno, line in enumerate(_first(form, "price_inputs").splitlines(), 1):
            if not line.strip():
                continue
            parts = [x.strip() for x in line.split("|")]
            if len(parts) != 8 or any(not x for x in parts):
                errors.append(f"index input line {lineno} needs 8 non-empty |-separated fields")
                continue
            # Index identity text is a short name/reference, like the
            # contract's own identity fields: past the name limit it is
            # a paste accident, refused naming line, field and actual
            # length, every over-long field at once.
            for field, value in (
                ("name_ar", parts[0]),
                ("name", parts[1]),
                ("index_source", parts[5]),
                ("index_reference", parts[6]),
            ):
                if len(value) > MAX_NAME_CHARS:
                    errors.append(
                        f"index input line {lineno} {field} is "
                        f"{len(value)} characters, over the "
                        f"{MAX_NAME_CHARS}-character limit; shorten it, "
                        "nothing was saved"
                    )
            if basis == "spd-gcc49-formula" and index_month(parts[7]) is None:
                errors.append(
                    f"index input line {lineno} period {parts[7]!r} "
                    "must be a YYYY-MM month so it can be compared "
                    "with the claim period"
                )
                continue
            price_inputs.append(
                {
                    "name_ar": parts[0],
                    "name": parts[1],
                    "coefficient_b": parts[2],
                    "base_index_io": parts[3],
                    "current_index_im": parts[4],
                    "index_source": parts[5],
                    "index_reference": parts[6],
                    "period": parts[7],
                }
            )
        fields["price_inputs_json"] = json.dumps(price_inputs)
        if basis == "spd-gcc49-formula":
            if not price_inputs:
                errors.append("indexed inputs required for the GCC 49 formula")
            elif fields["price_fixed_a"] is not None:
                try:
                    price_factor(fields["price_fixed_a"], price_inputs)
                except ValueError as exc:
                    errors.append(str(exc))
        fields["interest_enabled"] = _first(form, "interest_enabled").strip()
        if fields["interest_enabled"] not in ("", "yes", "no"):
            errors.append("unknown late-payment interest choice")
        fields["interest_rate_pct"] = number(
            "interest_rate_pct", "late-payment interest %", fields["interest_enabled"] == "yes", ZERO
        )
        fields["interest_day_count"] = _first(form, "interest_day_count").strip()
        if fields["interest_enabled"] == "yes" and fields["interest_day_count"] not in ("actual/365", "actual/360"):
            errors.append("interest day-count required when interest is agreed")
        completion = _first(form, "completion_date").strip()
        if completion:
            try:
                completion = importing.parse_date(completion, "completion date")
            except ValueError as exc:
                errors.append(str(exc))
        fields["completion_date"] = completion
        return fields, errors
