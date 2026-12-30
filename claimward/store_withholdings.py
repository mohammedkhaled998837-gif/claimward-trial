"""Withholding lines (GCC 44.7-44.9): money held from one certificate
until a named obligation is performed, then released in a later one.

A withholding belongs to a claim *number*, not one version of it: a
returned claim reworked as a new version, or a certified claim
superseded by a corrected version, is the same claim for withholding
purposes, so the held money is neither lost nor held twice across
versions.  Amounts are Decimal stored as TEXT, like all money here.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from .domain import WITHHOLDING_KINDS
from .money import ZERO
from .store_contracts import identity_key, name_too_long, reason_too_long
from .store_host import StoreHost


class WithholdingsMixin(StoreHost):
    def list_withholdings(self, contract_id: int) -> list[dict[str, Any]]:
        return [
            dict(r)
            for r in self.conn.execute(
                "SELECT * FROM withholdings WHERE contract_id=? ORDER BY claim_number, id",
                (contract_id,),
            )
        ]

    def get_withholding(self, withholding_id: int) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM withholdings WHERE id=?", (withholding_id,)).fetchone()
        return dict(row) if row else None

    def withholding_totals(self, contract_id: int, claim_number: int) -> tuple[Decimal, Decimal]:
        """(held from this claim number, released in this claim number)."""
        withheld = ZERO
        released = ZERO
        for row in self.list_withholdings(contract_id):
            if row["status"] == "withdrawn":
                continue
            if row["claim_number"] == claim_number:
                withheld += Decimal(row["amount"])
            if row["status"] == "released" and row["released_claim_number"] == claim_number:
                released += Decimal(row["amount"])
        return withheld, released

    def add_withholding(
        self,
        claim_id: int,
        amount: Decimal,
        obligation_kind: str,
        obligation_name: str,
        reason: str,
        release_condition: str,
    ) -> int | None:
        claim = self.get_claim(claim_id)
        if not claim or claim["status"] != "submitted":
            raise ValueError(
                "حجز مبلغ يتسجل على مستخلص مقدّم ولسه ما اعتمدش — "
                "withholding is recorded on a submitted, uncertified "
                "claim; nothing was recorded"
            )
        errors = [
            e
            for e in (
                reason_too_long("withholding reason", reason),
                reason_too_long("withholding release condition", release_condition),
                name_too_long("obligation_name", obligation_name),
            )
            if e
        ]
        if obligation_kind not in WITHHOLDING_KINDS:
            errors.append(
                "نوع الالتزام لازم يختار صراحة — choose the obligation "
                "kind (GCC 44.7, 44.8, 44.9 or a named other); "
                "nothing is preselected"
            )
        if obligation_kind == "other" and not obligation_name.strip():
            errors.append(
                "الالتزام الآخر لازم يتسمى — a withholding under 'other' must name the obligation it is held for"
            )
        if not reason.strip():
            errors.append("سبب الحجز لازم يتكتب — a withholding needs a written reason")
        if not release_condition.strip():
            errors.append(
                "شرط الإفراج لازم يتكتب — a withholding needs its "
                "release condition: what must be performed for the "
                "money to come back"
            )
        if Decimal(amount) <= 0:
            errors.append("مبلغ الحجز لازم يكون أكبر من صفر — withholding amount must be more than zero")
        if errors:
            raise ValueError("; ".join(errors))
        for row in self.list_withholdings(claim["contract_id"]):
            if (
                row["status"] != "withdrawn"
                and row["claim_number"] == claim["number"]
                and Decimal(row["amount"]) == Decimal(amount)
                and row["obligation_kind"] == obligation_kind
                and identity_key(row["obligation_name"]) == identity_key(obligation_name)
                and identity_key(row["reason"]) == identity_key(reason)
                and identity_key(row["release_condition"]) == identity_key(release_condition)
            ):
                raise ValueError(
                    "نفس الحجز مسجل أصلًا على المستخلص ده — the same "
                    "withholding (amount, obligation, reason and "
                    "release condition) is already recorded on this "
                    "claim; recording it again would hold the money "
                    "twice. Add a distinguishing reference to the "
                    "reason if it is genuinely a second withholding"
                )
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO withholdings (contract_id, claim_id,"
                " claim_number, amount, obligation_kind, obligation_name,"
                " reason, release_condition) VALUES (?,?,?,?,?,?,?,?)",
                (
                    claim["contract_id"],
                    claim_id,
                    claim["number"],
                    str(amount),
                    obligation_kind,
                    obligation_name.strip(),
                    reason.strip(),
                    release_condition.strip(),
                ),
            )
        return cur.lastrowid

    def _withholding_for_action(self, claim_id: int, withholding_id: int) -> tuple[dict[str, Any], dict[str, Any]]:
        claim = self.get_claim(claim_id)
        row = self.get_withholding(withholding_id)
        if not claim or not row or row["contract_id"] != claim["contract_id"]:
            raise ValueError(
                "الحجز مش من العقد ده — this withholding does not belong to this claim's contract; nothing was changed"
            )
        return claim, row

    def withdraw_withholding(self, claim_id: int, withholding_id: int) -> None:
        """Undo a withholding before the claim it is held from certifies
        (including on a submitted corrected version of that claim)."""
        claim, row = self._withholding_for_action(claim_id, withholding_id)
        if claim["status"] != "submitted" or claim["number"] != row["claim_number"] or row["status"] != "held":
            raise ValueError(
                "الحجز يتلغي من مستخلصه المقدّم قبل الاعتماد بس — a "
                "withholding is withdrawn only from its own submitted "
                "claim before certification; after certification the "
                "way back is a release in a later claim. Nothing was "
                "changed"
            )
        with self.conn:
            self.conn.execute("UPDATE withholdings SET status='withdrawn' WHERE id=?", (withholding_id,))

    def release_withholding(self, claim_id: int, withholding_id: int, release_note: str, release_date: str) -> None:
        """Credit a held withholding back in this (later) certificate."""
        claim, row = self._withholding_for_action(claim_id, withholding_id)
        errors = [
            e
            for e in (
                reason_too_long("withholding release note", release_note),
                None
                if release_note.strip()
                else "فعل الإفراج لازم يتسمى — a release needs the named act: "
                "what was performed, with its evidence reference",
                None if release_date.strip() else "تاريخ الإفراج المسجل مطلوب — release_date is required",
            )
            if e
        ]
        if errors:
            raise ValueError("; ".join(errors))
        if claim["status"] != "submitted":
            raise ValueError(
                "الإفراج يتسجل على مستخلص مقدّم ولسه ما اعتمدش — a "
                "release is recorded on a submitted, uncertified claim "
                "so it is credited in that certificate; nothing was "
                "changed"
            )
        if row["status"] != "held":
            raise ValueError(
                f"الحجز حالته {row['status']} مش محتجَز — this "
                f"withholding is {row['status']}, not held, so it "
                "cannot be released again; nothing was changed"
            )
        if row["claim_number"] >= claim["number"]:
            raise ValueError(
                "الإفراج يكون في مستخلص بعد مستخلص الحجز — a "
                "withholding is released in a claim after the claim "
                "it was held from; nothing was changed"
            )
        versions = [c for c in self.list_claims(claim["contract_id"]) if c["number"] == row["claim_number"]]
        certified = [c for c in versions if c["status"] == "certified"]
        if not certified or any(c["status"] in ("draft", "submitted") for c in versions):
            raise ValueError(
                "مستخلص الحجز لسه ما اعتمدش أو تصحيحه شغال — the "
                "claim this was held from is not certified yet, or a "
                "corrected version of it is in progress, so the held "
                "amount is not settled; nothing was changed"
            )
        # The money was held from that claim's certificate, so a
        # release cannot be dated before it: an earlier date would
        # credit the money back before it was ever held.  A legacy
        # certificate without a recorded date falls back to the end
        # of the claim period it certifies.
        held_from = max(
            (c.get("certificate_date") or c["period_to"] for c in certified),
        )
        try:
            released_on = date.fromisoformat(release_date.strip())
            held_from_date = date.fromisoformat(held_from)
        except ValueError:
            raise ValueError(
                f"تاريخ الإفراج {release_date.strip()} مش تاريخ صالح — "
                f"release_date {release_date.strip()} is not a valid "
                "date (YYYY-MM-DD); nothing was changed"
            ) from None
        if released_on < held_from_date:
            raise ValueError(
                f"تاريخ الإفراج {released_on.isoformat()} قبل شهادة "
                f"المستخلص المحجوز منه {held_from} — release_date "
                f"{released_on.isoformat()} is before the certificate "
                f"this money was held from ({held_from}, claim "
                f"{row['claim_number']}), so it cannot have released "
                "it; nothing was changed"
            )
        with self.conn:
            cur = self.conn.execute(
                "UPDATE withholdings SET status='released',"
                " released_claim_id=?, released_claim_number=?,"
                " release_note=?, release_date=? WHERE id=? AND status='held'",
                (claim_id, claim["number"], release_note.strip(), release_date.strip(), withholding_id),
            )
            if cur.rowcount != 1:
                raise ValueError(
                    "الحجز اتفرج عنه أصلًا — this withholding was "
                    "already released; releasing it again would pay "
                    "the held money twice. Nothing was changed"
                )

    def undo_release_withholding(self, claim_id: int, withholding_id: int) -> None:
        claim, row = self._withholding_for_action(claim_id, withholding_id)
        if (
            claim["status"] != "submitted"
            or row["status"] != "released"
            or row["released_claim_number"] != claim["number"]
        ):
            raise ValueError(
                "إلغاء الإفراج من مستخلص الإفراج المقدّم قبل الاعتماد "
                "بس — a release is undone only from its own submitted "
                "claim before certification; nothing was changed"
            )
        with self.conn:
            self.conn.execute(
                "UPDATE withholdings SET status='held',"
                " released_claim_id=NULL, released_claim_number=NULL,"
                " release_note='', release_date='' WHERE id=?",
                (withholding_id,),
            )
