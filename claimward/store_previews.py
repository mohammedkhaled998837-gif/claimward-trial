"""Import previews: a parsed file held for the user's confirmation,
then applied exactly as previewed or discarded."""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any

from .domain import from_jsonable, to_jsonable
from .store_contracts import identity_key
from .store_host import StoreHost


class PreviewsMixin(StoreHost):
    # -- import previews ---------------------------------------------------------
    def save_preview(
        self,
        contract_id: int,
        filename: str,
        rows: Sequence[dict[str, Any]],
        errors: Sequence[Any],
        sha256: str = "",
        delimiter: str | None = None,
        encoding: str = "utf-8",
    ) -> int | None:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO import_previews (contract_id, filename, rows_json,"
                " errors_json, sha256, delimiter, encoding)"
                " VALUES (?,?,?,?,?,?,?)",
                (contract_id, filename, json.dumps(to_jsonable(rows)), json.dumps(errors), sha256, delimiter, encoding),
            )
        return cur.lastrowid

    def consume_preview(self, preview_id: int) -> None:
        with self.conn:
            self.conn.execute("UPDATE import_previews SET consumed=1 WHERE id=?", (preview_id,))

    def apply_boq_preview(self, contract_id: int, preview_id: int) -> int:
        """Apply a BOQ preview atomically.

        Check-then-insert under BEGIN IMMEDIATE with a guarded consume,
        so two copies confirming the same preview produce one winner
        and named refusals, never a raw UNIQUE error or a double BOQ.
        Returns the number of items imported."""
        with self.immediate():
            row = self.conn.execute("SELECT * FROM import_previews WHERE id=?", (preview_id,)).fetchone()
            if not row or row["contract_id"] != contract_id:
                raise ValueError("معاينة الاستيراد غير موجودة — preview not found; 0 imported")
            if row["consumed"]:
                raise ValueError(
                    "المعاينة دي اتأكدت قبل كده — this import was "
                    "already applied; applying it again would double "
                    "the BOQ; 0 imported — ما دخلش حاجة جديدة"
                )
            if row["sha256"] and self.file_already_imported(contract_id, "boq", row["sha256"]):
                raise ValueError("الملف ده اتستورد قبل كده — already imported; 0 imported — ما دخلش حاجة جديدة")
            # Scope after money has moved enters only through an
            # approved variation order (GCC 42): a BOQ file adding
            # items once a claim stands submitted/certified would
            # put new scope into certified money with no VO number,
            # approval or reason.  Refused by name, preview left
            # unconsumed so it can still apply if the claim is
            # formally returned to draft.
            frozen = self.conn.execute(
                "SELECT number, status FROM claims WHERE contract_id=?"
                " AND status IN ('submitted','certified','superseded')"
                " ORDER BY number",
                (contract_id,),
            ).fetchall()
            if frozen:
                named = ", ".join(f"claim {r['number']} ({r['status']})" for r in frozen)
                raise ValueError(
                    f"استيراد مقايسة بعد {named} — BOQ import refused: "
                    f"{named} already stand(s) on this contract, so new "
                    "items are new scope and enter the money only "
                    "through an approved variation order with its "
                    "number, approval date and reference; record a VO "
                    "instead — 0 imported, nothing was recorded"
                )
            rows = from_jsonable(json.loads(row["rows_json"]))
            # Identity, not spelling: a preview row
            # differing from an existing item only by case, spaces
            # or zero-width characters clashes with that item, and
            # two such rows inside one preview clash with each other.
            existing = {
                identity_key(r["code"]): r["code"]
                for r in self.conn.execute("SELECT code FROM items WHERE contract_id=?", (contract_id,))
            }
            clashes: list[str] = []
            seen_keys: set[str] = set()
            for r in rows:
                key = identity_key(r["code"])
                if key in existing or key in seen_keys:
                    clashes.append(f"{r['code']} (existing {existing.get(key, r['code'])})")
                seen_keys.add(key)
            if clashes:
                raise ValueError(f"بنود موجودة أصلًا: {', '.join(clashes)} — nothing imported; 0 imported")
            cur = self.conn.execute("UPDATE import_previews SET consumed=1 WHERE id=? AND consumed=0", (preview_id,))
            if cur.rowcount != 1:
                raise ValueError("المعاينة دي اتأكدت قبل كده — this import was already applied; 0 imported")
            for r in rows:
                self.conn.execute(
                    "INSERT INTO items (contract_id, code, description,"
                    " unit, boq_qty, rate, source, variation_id, orig_boq_qty, orig_rate)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (
                        contract_id,
                        r["code"],
                        r["description"],
                        r["unit"],
                        str(r["qty"]),
                        str(r["rate"]),
                        "boq",
                        None,
                        str(r["qty"]),
                        str(r["rate"]),
                    ),
                )
            if row["sha256"]:
                self.conn.execute(
                    "INSERT INTO imported_files (contract_id, kind, sha256, filename, claim_id) VALUES (?,?,?,?,?)",
                    (contract_id, "boq", row["sha256"], row["filename"], None),
                )
            self.conn.execute(
                "INSERT INTO audit_trail (contract_id, action, details) VALUES (?,?,?)",
                (contract_id, "boq_imported", f"{row['filename']}: {len(rows)} items"),
            )
            return len(rows)

    def get_preview(self, preview_id: int) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM import_previews WHERE id=?", (preview_id,)).fetchone()
        if not row:
            return None
        preview = dict(row)
        preview["rows"] = from_jsonable(json.loads(preview["rows_json"]))
        preview["errors"] = json.loads(preview["errors_json"])
        return preview
