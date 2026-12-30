"""Advance instalments register (SPD PCC GCC 53.1 amount(s)/date(s))."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..domain import advance_total
from ..money import ZERO, fmt
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect


class AdvanceInstalmentsMixin(PageHost):
    def advance_instalments_page(self, contract_id: int, query: dict[str, str] | None = None) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_advance_instalments(contract_id)
        recorded_total = sum((Decimal(r["amount"]) for r in rows if r["status"] == "recorded"), ZERO)
        blocks = []
        for r in rows:
            status = "recorded" if r["status"] == "recorded" else "cancelled with reason"
            action = (
                f"""
<form method='post' action='/advance-instalments/{r["id"]}/cancel'>
<input name='reason' placeholder='Cancellation reason' required>
<button class='secondary'>Cancel instalment with reason</button></form>"""
                if r["status"] == "recorded"
                else f"""
<form method='post' action='/advance-instalments/{r["id"]}/restore'>
<input name='reason' placeholder='Restore reason' required>
<button class='secondary'>Restore instalment with reason</button></form>"""
            )
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>Amount: <span class='num'>{fmt(r["amount"])}</span>
{esc(contract["currency"])} | Date: {esc(r["instalment_date"])}
| Status: <strong>{status}</strong></p>
<form method='post' action='/advance-instalments/{r["id"]}/correct'>
<div class='grid'>
<div><label>Reference *</label>
<input name='reference' value='{esc(r["reference"])}' required></div>
<div><label>Amount *</label>
<input name='amount' value='{esc(r["amount"])}' required></div>
<div><label>Date *</label>
<input name='instalment_date' value='{esc(r["instalment_date"])}' required></div>
<div><label>Correction reason *</label>
<input name='reason' required></div>
</div><button class='secondary'>Correct instalment</button></form>
{action}
<p><small>{esc(r["history"])}</small></p></div>""")
        body = f"""
<h1>Advance instalments</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The PCC specifies the advance payment amount(s) and the date(s)
it is paid (GCC 53.1), and it is recovered by proportionate
deductions from payments (53.3). Record each instalment with its
reference, amount and date from the contract or bank advice; the
program does not guess an amount or a date, and recovery in any
claim is computed only on instalments dated up to the claim period
end — an instalment not yet due shows as scheduled later and is
not deducted early. Once an instalment is recorded, the instalments
are the advance record and are not combined with the old single
advance setting. Source: World Bank SPD Small Works GCC 53.1/53.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<p>recorded instalments total:
<span class='num'>{fmt(recorded_total)}</span> {esc(contract["currency"])}</p>
{"".join(blocks) or "<p>No instalments recorded yet — the contract's single advance setting is in force.</p>"}
<div class='card'><h2>New instalment</h2>
<form method='post' action='/contracts/{contract_id}/advance-instalments'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Amount *</label><input name='amount' required></div>
<div><label>Date *</label>
<input name='instalment_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
</div><button>Record instalment</button></form></div>"""
        body += self._advance_guarantees_section(contract, recorded_total, bool(rows), query or {})
        return page("Advance instalments", body)

    def create_advance_instalment(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in ("reference", "amount", "instalment_date")}
        try:
            self.store.create_advance_instalment(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/advance-instalments")
        self.store.audit(
            contract_id,
            "advance_instalment",
            f"{fields['reference']} {fields['amount']} {fields['instalment_date']}",
        )
        return redirect(f"/contracts/{contract_id}/advance-instalments")

    def advance_instalment_action(self, instalment_id: int, form: Form, action: str) -> Response:
        row = self.store.get_advance_instalment(instalment_id)
        if not row:
            return error_page(["advance instalment not found"], status=404)
        try:
            if action == "correct":
                self.store.correct_advance_instalment(
                    instalment_id,
                    {k: _first(form, k) for k in ("reference", "amount", "instalment_date", "reason")},
                )
            elif action == "cancel":
                self.store.set_advance_instalment_status(instalment_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_advance_instalment_status(instalment_id, "recorded", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown advance instalment action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/advance-instalments")
        self.store.audit(row["contract_id"], f"advance_instalment_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/advance-instalments")

    def _advance_guarantees_section(
        self, contract: dict[str, Any], instalments_total: Decimal, has_instalments: bool, query: dict[str, str]
    ) -> str:
        contract_id = contract["id"]
        currency = esc(contract["currency"])
        total = instalments_total if has_instalments else advance_total(contract)
        previous, _ = self.store.previous_position(contract_id)
        recovered = previous["advance_recovered_cum"]
        required = max(ZERO, total - recovered)
        guarantees = self.store.list_advance_guarantees(contract_id)
        standing = sum((Decimal(g["amount"]) for g in guarantees if g["status"] == "recorded"), ZERO)
        as_of = (query.get("as_of") or "").strip()
        if required == ZERO:
            verdict = "advance fully repaid; the guarantee can be released."
        elif standing < required:
            verdict = (
                f"guarantee shortfall: required {fmt(required)} {currency}, "
                f"recorded standing {fmt(standing)} {currency}, "
                f"shortfall {fmt(required - standing)} {currency}."
            )
        elif standing > required:
            verdict = (
                f"guarantee covers the required {fmt(required)} {currency}; "
                f"{fmt(standing - required)} {currency} is reducible as the advance is repaid."
            )
        else:
            verdict = f"guarantee covers the required {fmt(required)} {currency} exactly."
        blocks = []
        for g in guarantees:
            expired = bool(as_of) and g["status"] == "recorded" and g["expiry_date"] < as_of and required > ZERO
            status = "recorded" if g["status"] == "recorded" else "cancelled with reason"
            if expired:
                status += (
                    f" | expired {esc(g['expiry_date'])} before as_of {esc(as_of)}; "
                    f"required {fmt(required)} {currency} uncovered by an expired guarantee"
                )
            action = (
                f"""
<form method='post' action='/advance-guarantees/{g["id"]}/cancel'>
<input name='reason' placeholder='Cancellation reason' required>
<button class='secondary'>Cancel guarantee with reason</button></form>"""
                if g["status"] == "recorded"
                else f"""
<form method='post' action='/advance-guarantees/{g["id"]}/restore'>
<input name='reason' placeholder='Restore reason' required>
<button class='secondary'>Restore guarantee with reason</button></form>"""
            )
            blocks.append(f"""
<div class='card'><h3>{esc(g["reference"])}</h3>
<p>Bank: {esc(g["bank"])} | Amount:
<span class='num'>{fmt(g["amount"])}</span> {currency}
| Issued: {esc(g["issue_date"])} | Expiry: {esc(g["expiry_date"])}
| Status: <strong>{status}</strong></p>
<form method='post' action='/advance-guarantees/{g["id"]}/correct'>
<div class='grid'>
<div><label>Reference *</label>
<input name='reference' value='{esc(g["reference"])}' required></div>
<div><label>Bank *</label>
<input name='bank' value='{esc(g["bank"])}' required></div>
<div><label>Amount *</label>
<input name='amount' value='{esc(g["amount"])}' required></div>
<div><label>Issue date *</label>
<input name='issue_date' value='{esc(g["issue_date"])}' required></div>
<div><label>Expiry date *</label>
<input name='expiry_date' value='{esc(g["expiry_date"])}' required></div>
<div><label>Correction reason *</label>
<input name='reason' required></div>
</div><button class='secondary'>Correct guarantee</button></form>
{action}
<p><small>{esc(g["history"])}</small></p></div>""")
        return f"""
<h2>Advance payment guarantee</h2>
<p>The advance is paid against an unconditional bank guarantee
equal to the advance itself, progressively reduced by the amounts
repaid and effective until the advance is fully repaid (GCC 53.1).
Record each guarantee with its reference, bank, amount, and issue
and expiry dates from the guarantee document; the program does not
guess an amount or a date. Source: World Bank SPD Small Works
GCC 53.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<p>advance total: <span class='num'>{fmt(total)}</span> {currency}
| certified recovered cumulative:
<span class='num'>{fmt(recovered)}</span> {currency}
| guarantee still required:
<span class='num'>{fmt(required)}</span> {currency}
| recorded standing guarantees:
<span class='num'>{fmt(standing)}</span> {currency}</p>
<p><strong>{verdict}</strong></p>
<form method='get' action='/contracts/{contract_id}/advance-instalments'>
<label>judge expiry as of
<input name='as_of' value='{esc(as_of)}' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>Show</button></form>
{"".join(blocks) or "<p>no guarantee recorded yet.</p>"}
<div class='card'><h3>New guarantee</h3>
<form method='post' action='/contracts/{contract_id}/advance-guarantees'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Bank *</label><input name='bank' required></div>
<div><label>Amount *</label><input name='amount' required></div>
<div><label>Issue date *</label>
<input name='issue_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Expiry date *</label>
<input name='expiry_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
</div><button>Record guarantee</button></form></div>"""

    def create_advance_guarantee(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {
            k: _first(form, k) for k in ("reference", "bank", "amount", "issue_date", "expiry_date")
        }
        try:
            self.store.create_advance_guarantee(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/advance-instalments")
        self.store.audit(
            contract_id,
            "advance_guarantee",
            f"{fields['reference']} {fields['amount']} {fields['expiry_date']}",
        )
        return redirect(f"/contracts/{contract_id}/advance-instalments")

    def advance_guarantee_action(self, guarantee_id: int, form: Form, action: str) -> Response:
        row = self.store.get_advance_guarantee(guarantee_id)
        if not row:
            return error_page(["advance guarantee not found"], status=404)
        try:
            if action == "correct":
                self.store.correct_advance_guarantee(
                    guarantee_id,
                    {
                        k: _first(form, k)
                        for k in ("reference", "bank", "amount", "issue_date", "expiry_date", "reason")
                    },
                )
            elif action == "cancel":
                self.store.set_advance_guarantee_status(guarantee_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_advance_guarantee_status(guarantee_id, "recorded", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown advance guarantee action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/advance-instalments")
        self.store.audit(row["contract_id"], f"advance_guarantee_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/advance-instalments")
