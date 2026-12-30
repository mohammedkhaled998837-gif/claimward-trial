"""Claim status transitions and the certified previous position.

Composed into ClaimsMixin (store_claims.py) with the draft-quantity
methods, so the Store surface is unchanged.  Decimals are stored as
TEXT so no binary floating point ever touches money or quantities.
"""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from .domain import ZERO_PREVIOUS, adjust_rate_parts, from_jsonable, to_jsonable
from .money import ZERO, Rounding, fmt
from .store_host import StoreHost


class ClaimStatusMixin(StoreHost):
    # The only claim status transitions, each from exactly one state.
    _CLAIM_TRANSITIONS = {"submitted": "draft", "certified": "submitted"}

    def set_claim_status(
        self,
        claim_id: int,
        status: str,
        snapshot: dict[str, Any] | None = None,
        certified_snapshot: dict[str, Any] | None = None,
        certificate_date: str | None = None,
        submitted_date: str | None = None,
    ) -> None:
        # Same-copy threads share one connection; serialize them so
        # the atomic UPDATE below decides between copies, not threads
        # interleaving one transaction.
        with self._write_lock:
            self._set_claim_status_locked(
                claim_id,
                status,
                snapshot=snapshot,
                certified_snapshot=certified_snapshot,
                certificate_date=certificate_date,
                submitted_date=submitted_date,
            )

    def _set_claim_status_locked(
        self,
        claim_id: int,
        status: str,
        snapshot: dict[str, Any] | None = None,
        certified_snapshot: dict[str, Any] | None = None,
        certificate_date: str | None = None,
        submitted_date: str | None = None,
    ) -> None:
        """Atomic transition: the expected state is part of the UPDATE.

        Two copies of the program on one database file can both pass
        the page's status check; only the first UPDATE matches, the
        loser changes nothing (frozen snapshot and recorded date stay
        the winner's) and is refused by name before any audit row.
        """
        expected = self._CLAIM_TRANSITIONS.get(status)
        if expected is None:
            raise ValueError(f"حالة مستخلص غير معروفة: {status} — unknown claim status {status!r}; nothing was changed")
        with self.conn:
            if snapshot is not None:
                cur = self.conn.execute(
                    "UPDATE claims SET status=?, snapshot_json=?,"
                    " submitted_at=datetime('now'), submitted_date=?"
                    " WHERE id=? AND status=?",
                    (status, json.dumps(to_jsonable(snapshot)), submitted_date or "", claim_id, expected),
                )
            elif certified_snapshot is not None:
                cur = self.conn.execute(
                    "UPDATE claims SET status=?, certified_snapshot_json=?,"
                    " certified_at=datetime('now'), certificate_date=?"
                    " WHERE id=? AND status=?",
                    (status, json.dumps(to_jsonable(certified_snapshot)), certificate_date or "", claim_id, expected),
                )
            else:
                cur = self.conn.execute(
                    "UPDATE claims SET status=? WHERE id=? AND status=?", (status, claim_id, expected)
                )
            if cur.rowcount != 1:
                row = self.conn.execute("SELECT status FROM claims WHERE id=?", (claim_id,)).fetchone()
                current = row["status"] if row else "not found"
                raise ValueError(
                    f"المستخلص حالته دلوقتي {current}، والانتقال لـ"
                    f"{status} لازم يبدأ من {expected} — claim is "
                    f"{current}, not {expected}, so it cannot become "
                    f"{status}; another copy may have done it first. "
                    "Nothing was changed"
                )

    def last_certified(
        self, contract_id: int, before_number: int | None = None
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        query = "SELECT * FROM claims WHERE contract_id=? AND status='certified'"
        params: list[Any] = [contract_id]
        if before_number is not None:
            query += " AND number < ?"
            params.append(before_number)
        query += " ORDER BY number DESC, version DESC LIMIT 1"
        row = self.conn.execute(query, params).fetchone()
        if not row or not row["certified_snapshot_json"]:
            return None, None
        snapshot = from_jsonable(json.loads(row["certified_snapshot_json"]))
        return dict(row), snapshot

    def _certified_chain(self, contract_id: int, before_number: int | None = None) -> list[dict[str, Any]]:
        """Certified snapshots in claim order, latest version per number."""
        query = "SELECT * FROM claims WHERE contract_id=? AND status='certified'"
        params: list[Any] = [contract_id]
        if before_number is not None:
            query += " AND number < ?"
            params.append(before_number)
        query += " ORDER BY number ASC, version ASC"
        by_number: dict[int, dict[str, Any]] = {}
        for row in self.conn.execute(query, params).fetchall():
            if row["certified_snapshot_json"]:
                by_number[row["number"]] = from_jsonable(json.loads(row["certified_snapshot_json"]))
        return [by_number[number] for number in sorted(by_number)]

    def certified_price_adjustment_total(self, contract_id: int, before_number: int | None = None) -> Decimal:
        """Price adjustment certified before a claim, read from the
        certified claims themselves (latest version per number),
        never as the residual of a previous gross."""
        return sum(
            (
                Decimal(snapshot["summary"].get("price_adjustment") or ZERO)
                for snapshot in self._certified_chain(contract_id, before_number)
            ),
            ZERO,
        )

    def _legacy_rate_parts(
        self, contract_id: int, before_number: int | None, code: str, approved_amount: Decimal
    ) -> tuple[list[dict[str, Decimal]], dict[str, Any] | None]:
        """Rebuild one item's rate parts from the approved chain.

        Certified before rate parts were recorded, a snapshot prints
        only its own rate; the whole certified quantity must not be
        repriced at that last rate.  Each claim's movement stands at
        the rate printed in that claim, and a reduction (a consultant
        quantity deduction) comes off the most recent part first.
        If the rebuilt amount is not within one piastre of rounding
        per certified claim of the approved amount, no split is
        guessed: the mismatch is returned (item, rebuilt, approved)
        so pages can open with a warning and only calculating,
        submitting or certifying a claim containing the item is
        refused by name.
        """
        contract = self.get_contract(contract_id)
        rnd = Rounding(contract["rounding_rule"]) if contract else Rounding("line_half_up_2")
        parts: list[dict[str, Decimal]] = []
        prev_qty = ZERO
        claims_seen = 0
        for snapshot in self._certified_chain(contract_id, before_number):
            line = next((entry for entry in snapshot["lines"] if entry["code"] == code), None)
            if line is None:
                continue
            claims_seen += 1
            cum_qty = Decimal(line["cum_qty"])
            if line.get("rate_parts"):
                parts = [{"qty": Decimal(part["qty"]), "rate": Decimal(part["rate"])} for part in line["rate_parts"]]
            else:
                rate = Decimal(line["rate"]) if line.get("rate") is not None else ZERO
                parts = adjust_rate_parts(parts, cum_qty - prev_qty, rate)
            prev_qty = cum_qty
        rebuilt = sum((rnd.line_amount(part["qty"], part["rate"]) for part in parts), ZERO)
        tolerance = Decimal("0.01") * claims_seen
        if abs(rebuilt - approved_amount) > tolerance:
            return [], {
                "code": code,
                "rebuilt": rebuilt,
                "approved": approved_amount,
                "message": (
                    f"بند {code}: أجزاء الفئة المبنية من سلسلة المستخلصات "
                    f"المعتمدة بتدي {fmt(rebuilt)} والمعتمد المطبوع "
                    f"{fmt(approved_amount)}، فرق أكبر من قرش تقريب لكل "
                    f"مستخلص. اللي يتعمل: صحّح التراكمي المعتمد المطبوع "
                    f"للبند {code} في آخر مستخلص معتمد لحد ما يطابق "
                    f"{fmt(rebuilt)} (أو صحّح كميات/فئات السلسلة المعتمدة)، "
                    "وبعدين قدّم أو اعتمد تاني — item "
                    f"{code}: rate parts rebuilt from the approved claim "
                    f"chain give {fmt(rebuilt)} but the approved cumulative "
                    f"amount is {fmt(approved_amount)}, more than one "
                    "piastre of rounding per certified claim apart; "
                    f"correct the printed certified cumulative for item "
                    f"{code} in the last certified claim so it matches "
                    f"{fmt(rebuilt)} (or correct the certified chain), "
                    "then submit or certify again; nothing was computed"
                ),
            }
        return parts, None

    def legacy_mismatch_errors(
        self, contract_id: int, before_number: int | None = None, codes: Any = None
    ) -> list[str]:
        """Named refusals for legacy parts that do not match certified.

        Only calculating, submitting or certifying a claim containing
        the item is refused; viewing pages never is.  ``codes`` limits
        the refusal to items the claim contains.
        """
        _, per_item = self.previous_position(contract_id, before_number=before_number)
        errors = []
        for code, entry in per_item.items():
            mismatch = entry.get("legacy_mismatch")
            if mismatch and (codes is None or code in codes):
                errors.append(mismatch["message"])
        return errors

    def previous_position(
        self, contract_id: int, before_number: int | None = None
    ) -> tuple[dict[str, Decimal], dict[str, dict[str, Any]]]:
        """Certified previous summary + per-item certified qty/amount."""
        claim, snapshot = self.last_certified(contract_id, before_number)
        if snapshot is None:
            return dict(ZERO_PREVIOUS), {}
        summary = snapshot["summary"]
        # A snapshot certified before a position key existed (for
        # example withholding_held_cum) carries zero for it: nothing
        # was held under a rule the program did not have yet.
        previous = {key: (Decimal(summary[key]) if summary.get(key) is not None else ZERO) for key in ZERO_PREVIOUS}
        if summary.get("price_adjustment_cum") is None:
            # Certified before the cumulative was frozen: read it
            # from the certified claims themselves.
            previous["price_adjustment_cum"] = self.certified_price_adjustment_total(contract_id, before_number)
        per_item: dict[str, dict[str, Any]] = {}
        for line in snapshot["lines"]:
            cum_qty = Decimal(line["cum_qty"])
            rate = Decimal(line["rate"]) if line.get("rate") is not None else ZERO
            parts = [
                {"qty": Decimal(part["qty"]), "rate": Decimal(part["rate"])} for part in line.get("rate_parts") or []
            ]
            mismatch = None
            if not parts and cum_qty != 0:
                parts, mismatch = self._legacy_rate_parts(
                    contract_id, before_number, line["code"], Decimal(line["cum_amount"])
                )
            per_item[line["code"]] = {
                "cum_qty": cum_qty,
                "cum_amount": Decimal(line["cum_amount"]),
                "rate": rate,
                "rate_parts": parts,
                "legacy_mismatch": mismatch,
            }
        return previous, per_item

    def rate_change_decision(
        self, contract_id: int, code: str, prev_rate: Decimal, current_rate: Decimal
    ) -> dict[str, Any] | None:
        """The approved VO decision behind an item's rate change.

        The latest applied, non-withdrawn VO line that moved this item
        from ``prev_rate`` to ``current_rate``.  Its stored scope says
        whether the amendment includes quantities certified before the
        change; a VO recorded before the scope existed carries no
        scope, and certified quantities then stay at the old rate.
        Returns None when no such VO line exists (the rate reached its
        current value another way): certified quantities still stay at
        their certified rate, with no named difference line.
        """
        if prev_rate == current_rate:
            return None
        rows = self.conn.execute(
            "SELECT v.number AS number, v.approval_ref AS approval_ref,"
            " l.rate AS rate, l.prev_rate AS prev_rate,"
            " l.rate_change_scope AS rate_change_scope"
            " FROM variations v JOIN variation_lines l ON l.variation_id = v.id"
            " WHERE v.contract_id = ? AND v.approved = 1 AND v.applied = 1"
            " AND v.withdrawn = 0 AND l.code = ? AND l.rate IS NOT NULL"
            " AND l.prev_rate IS NOT NULL ORDER BY v.id DESC, l.id DESC",
            (contract_id, code),
        ).fetchall()
        for row in rows:
            if Decimal(row["prev_rate"]) == prev_rate and Decimal(row["rate"]) == current_rate:
                return {
                    "number": row["number"],
                    "approval_ref": row["approval_ref"],
                    "includes_certified": row["rate_change_scope"] == "includes_certified",
                    "label": f"VO {row['number']} ({row['approval_ref']})",
                }
        return None
