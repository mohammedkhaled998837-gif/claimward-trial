"""SQLite storage: one domain of the store.

Decimals are stored as TEXT so no binary floating point ever touches
money or quantities in the database either.
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal
from typing import Any

from .money import Rounding
from .store_contracts_variations import RATE_CHANGE_SCOPES, ContractsVariationsMixin, variation_line_value
from .store_identity import (
    CONTRACT_NAME_FIELDS,
    CONTRACT_TERMS_SETTINGS,
    MAX_NAME_CHARS,
    MAX_TITLE_CHARS,
    contract_name_errors,
    identity_key,
    name_too_long,
    reason_too_long,
)

__all__ = [
    "CONTRACT_NAME_FIELDS",
    "CONTRACT_TERMS_SETTINGS",
    "MAX_NAME_CHARS",
    "MAX_TITLE_CHARS",
    "ContractsMixin",
    "RATE_CHANGE_SCOPES",
    "variation_line_value",
    "contract_name_errors",
    "identity_key",
    "name_too_long",
    "reason_too_long",
]


class ContractsMixin(ContractsVariationsMixin):
    def create_contract(self, fields: dict[str, Any]) -> int | None:
        name_errors = contract_name_errors(fields)
        if name_errors:
            raise ValueError("; ".join(name_errors))
        cols = [
            "name",
            "owner",
            "consultant",
            "project",
            "currency",
            "country",
            "rule_set",
            "contract_amount",
            *CONTRACT_TERMS_SETTINGS,
            "completion_date",
            "rounding_rule",
            "contract_number",
            "contractor",
            "contractor_address",
            "payee",
            "contact",
            "defects_liability_months",
            "defects_liability_days",
            "payment_due_days",
            "rerate_mode",
            "rerate_qty_threshold_pct",
            "rerate_value_threshold_pct",
            "engineer",
            "fiscal_year_start_month",
            "price_adjustment_basis",
            "price_fixed_a",
            "price_inputs_json",
            "price_retention_base",
            "interest_enabled",
            "interest_rate_pct",
            "interest_day_count",
        ]
        # Omit missing/None columns so schema defaults apply: an explicit
        # NULL would defeat DEFAULT '' on NOT NULL settings columns (e.g.
        # price_adjustment_basis, where '' is the recorded "not recorded"
        # value and nothing is adjusted) and crash with IntegrityError.
        present = [col for col in cols if fields.get(col) is not None]
        values = [str(fields[col]) if isinstance(fields[col], Decimal) else fields[col] for col in present]
        cur = self.conn.execute(
            f"INSERT INTO contracts ({','.join(present)}) VALUES ({','.join('?' * len(present))})", values
        )
        self.conn.commit()
        return cur.lastrowid

    def list_contracts(self) -> list[dict[str, Any]]:
        return [dict(r) for r in self.conn.execute("SELECT * FROM contracts ORDER BY id")]

    def get_contract(self, contract_id: int) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM contracts WHERE id=?", (contract_id,)).fetchone()
        if not row:
            return None
        contract = dict(row)
        # Staged advance instalments ride with the contract so claim
        # computation and its frozen snapshot carry the same record.
        contract["advance_instalments"] = self.list_advance_instalments(contract_id)
        return contract

    # -- items ---------------------------------------------------------------
    def list_items(self, contract_id: int) -> list[dict[str, Any]]:
        return [
            dict(r) for r in self.conn.execute("SELECT * FROM items WHERE contract_id=? ORDER BY code", (contract_id,))
        ]

    def add_items(
        self,
        contract_id: int,
        rows: Iterable[dict[str, Any]],
        source: str = "boq",
        variation_id: int | None = None,
    ) -> None:
        with self.conn:
            for row in rows:
                self.conn.execute(
                    "INSERT INTO items (contract_id, code, description, unit,"
                    " boq_qty, rate, source, variation_id, orig_boq_qty, orig_rate)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (
                        contract_id,
                        row["code"],
                        row["description"],
                        row["unit"],
                        str(row["qty"]),
                        str(row["rate"]),
                        source,
                        variation_id,
                        str(row["qty"]),
                        str(row["rate"]),
                    ),
                )

    def boq_total(self, contract_id: int, rounding: Rounding) -> Decimal:
        """The imported BOQ total: figures as imported, so an approved
        variation order changing an item's quantity or rate never
        moves it (the change lives in the revised contract value)."""
        amounts: list[Decimal] = []
        for item in self.list_items(contract_id):
            if item["source"] == "boq":
                amounts.append(
                    rounding.line_amount(
                        item.get("orig_boq_qty") or item["boq_qty"], item.get("orig_rate") or item["rate"]
                    )
                )
        return rounding.total(amounts)
