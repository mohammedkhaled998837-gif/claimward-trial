"""Contract settings, deletions, audit, and subcontractor totals,
with claim and variation undo paths re-exported."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING, Any

from .domain import from_jsonable
from .money import ZERO
from .store_archive_guard import archived_guard
from .store_contracts import CONTRACT_TERMS_SETTINGS, contract_name_errors, identity_key
from .store_identity import CONTRACT_COLUMNS
from .store_undo_claims import (
    _create_corrected_claim,
    _create_rework_claim,
    _delete_claim,
    _delete_deduction,
    _delete_measurement_sheet,
    _return_claim,
    _return_claim_to_draft,
    _supersede_claim,
    _undo_return_claim,
)
from .store_undo_variations import _amend_variation, _later_applied_vo_codes, _update_variation, _withdraw_variation

if TYPE_CHECKING:
    from .store import Store

__all__ = [
    "_file_already_imported",
    "_record_imported_file",
    "_forget_imported_file",
    "_update_contract_settings",
    "_delete_boq_items",
    "_delete_item",
    "_delete_deduction",
    "_delete_measurement_sheet",
    "_delete_claim",
    "_create_corrected_claim",
    "_supersede_claim",
    "_return_claim_to_draft",
    "_later_applied_vo_codes",
    "_withdraw_variation",
    "_update_variation",
    "_amend_variation",
    "_return_claim",
    "_undo_return_claim",
    "_create_rework_claim",
    "_audit",
    "_list_audit",
    "_count_audit",
    "_delete_contract",
    "_subcontractor_totals",
]


def _file_already_imported(self: Store, contract_id: int, kind: str, sha256: str) -> dict[str, Any] | None:
    row = self.conn.execute(
        "SELECT * FROM imported_files WHERE contract_id=? AND kind=? AND sha256=?", (contract_id, kind, sha256)
    ).fetchone()
    return dict(row) if row else None


@archived_guard("contract", "record_imported_file")
def _record_imported_file(
    self: Store, contract_id: int, kind: str, sha256: str, filename: str, claim_id: int | None = None
) -> None:
    with self.conn:
        self.conn.execute(
            "INSERT INTO imported_files (contract_id, kind, sha256, filename, claim_id) VALUES (?,?,?,?,?)",
            (contract_id, kind, sha256, filename, claim_id),
        )


@archived_guard("contract", "forget_imported_file")
def _forget_imported_file(self: Store, contract_id: int, kind: str, sha256: str) -> None:
    with self.conn:
        self.conn.execute(
            "DELETE FROM imported_files WHERE contract_id=? AND kind=? AND sha256=?", (contract_id, kind, sha256)
        )


# Settings the frozen figures were computed from, or are read
# under.  Changing one after claims were submitted/certified or
# payments recorded relabels that history (the portfolio prints
# contract_amount as the original contract value, the fiscal-year
# start month groups certified claims into report years, the rule
# set names the source the certified figures were produced under,
# and the rerate thresholds decide whether a quantity change
# reprices), so it needs the same explicit named decision as a
# currency change; the certified snapshot itself never moves
# either way.
HISTORY_SETTINGS = (
    "contract_amount",
    "completion_date",
    *CONTRACT_TERMS_SETTINGS,
    "defects_liability_months",
    "defects_liability_days",
    "payment_due_days",
    "rounding_rule",
    "fiscal_year_start_month",
    "rule_set",
    "rerate_mode",
    "rerate_qty_threshold_pct",
    "rerate_value_threshold_pct",
)


def _same_setting(old: object, new: object) -> bool:
    old_text = "" if old is None else str(old).strip()
    new_text = "" if new is None else str(new).strip()
    if old_text == new_text:
        return True
    try:
        return Decimal(old_text) == Decimal(new_text)
    except InvalidOperation:
        return False


# The closed column list of a contract settings update: exactly
# CONTRACT_COLUMNS, the columns create_contract writes.
CONTRACT_SETTINGS_COLUMNS = frozenset(CONTRACT_COLUMNS)


@archived_guard("contract", "update_contract_settings")
def _update_contract_settings(self: Store, contract_id: int, fields: dict[str, Any]) -> None:
    fields = dict(fields)
    confirm_currency = str(fields.pop("confirm_currency_change", "") or "") == "1"
    confirm_history = str(fields.pop("confirm_settings_history_change", "") or "") == "1"
    unknown = sorted(set(fields) - CONTRACT_SETTINGS_COLUMNS)
    if unknown:
        raise ValueError(
            f"contract settings field {unknown[0]} is not in the closed list "
            f"{sorted(CONTRACT_SETTINGS_COLUMNS)} — refused, nothing changed"
        )
    if not fields:
        raise ValueError("Refused — no contract settings field was sent; nothing changed")
    contract = self.get_contract(contract_id)
    if contract and not confirm_history:
        changed = [
            (key, contract.get(key), fields[key])
            for key in HISTORY_SETTINGS
            if key in fields and not _same_setting(contract.get(key), fields[key])
        ]
        if changed:
            frozen = self.conn.execute(
                "SELECT COUNT(*) AS n FROM claims WHERE contract_id=?"
                " AND status IN ('submitted','certified','superseded')",
                (contract_id,),
            ).fetchone()["n"]
            payments = self.conn.execute(
                "SELECT COUNT(*) AS n FROM payments WHERE contract_id=?", (contract_id,)
            ).fetchone()["n"]
            if frozen or payments:
                named = "; ".join(f"{key} {old} -> {new}" for key, old, new in changed)
                raise ValueError(
                    f"Refused — changing contract settings ({named}) after {frozen} "
                    f"submitted/certified claim(s) and {payments} recorded payment(s) "
                    "would relabel frozen history computed from the "
                    "old settings (the certified figures themselves "
                    "stay frozen). If the contract settings "
                    "themselves were recorded wrong, tick "
                    "confirm_settings_history_change on the settings "
                    "screen to record that decision explicitly. "
                    "Nothing was saved."
                )
    if "currency" in fields:
        old = (contract or {}).get("currency") or ""
        new = str(fields["currency"] or "").strip()
        fields["currency"] = new
        if contract and identity_key(new) != identity_key(old):
            # Submitted/certified claims and recorded payments are
            # frozen history in the old currency:
            # relabelling them under a new currency silently would
            # rewrite what the portfolio says was certified and
            # paid.  The correction stays possible from the screen,
            # but only as an explicit named decision.
            frozen = self.conn.execute(
                "SELECT COUNT(*) AS n FROM claims WHERE contract_id=?"
                " AND status IN ('submitted','certified','superseded')",
                (contract_id,),
            ).fetchone()["n"]
            payments = self.conn.execute(
                "SELECT COUNT(*) AS n FROM payments WHERE contract_id=?", (contract_id,)
            ).fetchone()["n"]
            if (frozen or payments) and not confirm_currency:
                raise ValueError(
                    f"Refused — changing the currency from {old} to {new} would relabel {frozen} "
                    f"submitted/certified claim(s) and {payments} "
                    "recorded payment(s) whose figures are frozen in "
                    f"{old} (the certified CSV keeps {old}). If the "
                    "contract currency itself was recorded wrong, "
                    "tick confirm_currency_change on the settings "
                    "screen to record that decision explicitly. "
                    "Nothing was saved."
                )
    name_errors = contract_name_errors(fields)
    if name_errors:
        raise ValueError("; ".join(name_errors))
    cols = list(fields)
    assignments = ", ".join(f"{c}=?" for c in cols)
    values = [str(fields[c]) if isinstance(fields[c], Decimal) else fields[c] for c in cols]
    with self.conn:
        self.conn.execute(f"UPDATE contracts SET {assignments} WHERE id=?", (*values, contract_id))


@archived_guard("contract", "delete_boq_items")
def _delete_boq_items(self: Store, contract_id: int) -> bool:
    """Reverse a BOQ import.  Refuses when claims/variations use items."""
    claims = self.conn.execute("SELECT COUNT(*) AS n FROM claims WHERE contract_id=?", (contract_id,)).fetchone()["n"]
    vos = self.conn.execute(
        "SELECT COUNT(*) AS n FROM variations WHERE contract_id=? AND withdrawn = 0", (contract_id,)
    ).fetchone()["n"]
    if claims or vos:
        return False
    with self.conn:
        self.conn.execute("DELETE FROM items WHERE contract_id=? AND source='boq'", (contract_id,))
        self.conn.execute("DELETE FROM imported_files WHERE contract_id=? AND kind='boq'", (contract_id,))
    return True


@archived_guard("contract", "delete_item")
def _delete_item(self: Store, contract_id: int, item_id: int) -> bool:
    item = self.conn.execute("SELECT id FROM items WHERE id=? AND contract_id=?", (item_id, contract_id)).fetchone()
    if not item:
        raise ValueError(f"item {item_id} does not exist on contract {contract_id}; nothing was deleted")
    used = self.conn.execute("SELECT COUNT(*) AS n FROM claim_lines WHERE item_id=?", (item_id,)).fetchone()["n"]
    if used:
        return False
    with self.conn:
        self.conn.execute("DELETE FROM items WHERE id=? AND contract_id=?", (item_id, contract_id))
    return True


def _audit(self: Store, contract_id: int, action: str, details: str = "") -> None:
    with self.conn:
        self.conn.execute(
            "INSERT INTO audit_trail (contract_id, action, details) VALUES (?,?,?)", (contract_id, action, details)
        )


def _list_audit(self: Store, contract_id: int, limit: int = 50) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM audit_trail WHERE contract_id=? ORDER BY id DESC LIMIT ?", (contract_id, limit)
        )
    ]


def _count_audit(self: Store, contract_id: int) -> int:
    return int(self.conn.execute("SELECT COUNT(*) FROM audit_trail WHERE contract_id=?", (contract_id,)).fetchone()[0])


def _delete_contract(self: Store, contract_id: int) -> bool:
    if not self.get_contract(contract_id):
        raise ValueError(f"Refused — contract {contract_id} not found; nothing was deleted")
    claims = self.conn.execute("SELECT COUNT(*) AS n FROM claims WHERE contract_id=?", (contract_id,)).fetchone()["n"]
    if claims:
        return False
    with self.conn:
        self.conn.execute(
            "DELETE FROM variation_lines WHERE variation_id IN (SELECT id FROM variations WHERE contract_id=?)",
            (contract_id,),
        )
        self.conn.execute("DELETE FROM variations WHERE contract_id=?", (contract_id,))
        self.conn.execute("DELETE FROM items WHERE contract_id=?", (contract_id,))
        self.conn.execute("DELETE FROM imported_files WHERE contract_id=?", (contract_id,))
        self.conn.execute("DELETE FROM import_previews WHERE contract_id=?", (contract_id,))
        self.conn.execute("DELETE FROM audit_trail WHERE contract_id=?", (contract_id,))
        self.conn.execute("DELETE FROM contracts WHERE id=?", (contract_id,))
    return True


def _subcontractor_totals(self: Store, contract_id: int, as_of: str) -> dict[str, Any]:

    as_of_date = date.fromisoformat(as_of)
    _, per_item = self.previous_position(contract_id)
    linked = {
        i["main_item_code"] for sub in self.list_subcontracts(contract_id) for i in self.list_sub_items(sub["id"])
    }
    main_value = sum((per_item[c]["cum_amount"] for c in linked if c in per_item), ZERO)
    by_currency: dict[Any, Any] = {}
    for sub in self.list_subcontracts(contract_id):
        totals = by_currency.setdefault(
            sub["currency"],
            {
                key: ZERO
                for key in (
                    "certified_gross",
                    "retention_held",
                    "advance_recovered",
                    "back_charges",
                    "net_payable",
                    "paid",
                    "outstanding",
                    "overdue",
                    "carried_forward",
                    "not_yet_computable",
                    "overpaid",
                )
            },
        )
        latest: dict[str, Any] | None = None
        sub_outstanding = sub_overpaid = gross_overdue = gross_nyc = ZERO
        # One chain per claim number: the original version stays in
        # its certificate month, each correction contributes only
        # its difference in its own certificate month, so totals
        # as_of a closed month never change when a later correction
        # lands. Payments follow the chain (they move to the newest
        # version on supersede) and count by paid_date.
        chains: dict[int, list[dict[str, Any]]] = {}
        for claim in self.list_sub_claims(sub["id"]):
            chains.setdefault(claim["number"], []).append(claim)
        for number in sorted(chains):
            chain = chains[number]
            versions = [
                c
                for c in chain
                if c["status"] in ("certified", "superseded")
                and c.get("snapshot_json")
                and c.get("certified_date")
                and c["certified_date"] <= as_of
            ]
            if not versions:
                continue
            summary: dict[str, Any] = {}
            previous: dict[str, Any] | None = None
            for version in versions:
                summary = from_jsonable(json.loads(version["snapshot_json"]))["summary"]
                latest = summary
                for key in ("certified_gross", "back_charges", "net_payable"):
                    amount = Decimal(summary[key])
                    if previous is not None:
                        amount -= Decimal(previous[key])
                    totals[key] += amount
                previous = summary
            paid = sum(
                (
                    Decimal(pay["amount"])
                    for version in chain
                    for pay in self.list_sub_payments(version["id"])
                    if pay["paid_date"] <= as_of and (not pay["reversed"] or pay["reversed_on"] > as_of)
                ),
                ZERO,
            )
            totals["paid"] += paid
            balance = Decimal(summary["net_payable"]) + Decimal(summary.get("overpayment_offset") or ZERO) - paid
            totals["outstanding"] += balance
            sub_outstanding += balance
            sub_overpaid += max(ZERO, -balance)
            if balance > 0:
                # Due counts from the first certificate in the
                # chain: a correction never resets the debt age.
                base = self.sub_due_base_date(sub, chain[-1])
                due_text = self.sub_due_date(sub, chain[-1]) if base and base <= as_of else ""
                due = date.fromisoformat(due_text) if due_text else None
                if due is None:
                    gross_nyc += balance
                elif due < as_of_date:
                    gross_overdue += balance
        totals["overpaid"] += sub_overpaid
        totals["overdue"] += max(ZERO, min(sub_outstanding, gross_overdue - sub_overpaid))
        totals["not_yet_computable"] += max(ZERO, min(sub_outstanding, gross_nyc - sub_overpaid))
        if latest:
            totals["retention_held"] += Decimal(latest["retention_held_cum"])
            totals["advance_recovered"] += Decimal(latest["advance_recovered_cum"])
            totals["carried_forward"] += Decimal(latest["carried_forward_cum"])
    if len(by_currency) == 1:
        totals = dict(next(iter(by_currency.values())))
    else:
        totals = {
            key: ZERO
            for key in (
                "certified_gross",
                "retention_held",
                "advance_recovered",
                "back_charges",
                "net_payable",
                "paid",
                "outstanding",
                "overdue",
                "carried_forward",
                "not_yet_computable",
                "overpaid",
            )
        }
    totals["main_certified_value"] = main_value
    totals["by_currency"] = by_currency
    return totals
