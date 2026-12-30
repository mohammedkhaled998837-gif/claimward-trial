"""Early warning register page (SPD GCC 35)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..money import fmt
from ..store_early_warnings import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_EFFECT_AR = {
    "quality": "quality of the work",
    "price": "increase the Contract Price",
    "delay": "delay the Works",
    "other_named": "other named effect",
}
_FIELDS = ENTRY_FIELDS


class EarlyWarningsMixin(PageHost):
    def early_warnings_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "early-warnings")
        if error is not None:
            return error
        rows = self.store.list_early_warnings(contract_id)
        exposure = self.store.early_warning_exposure(contract_id)
        if exposure:
            exposure_lines = "<br>".join(
                f"standing estimated price exposure {esc(currency)}: <strong>{fmt(total)}</strong>"
                for currency, total in sorted(exposure.items())
            )
        else:
            exposure_lines = "standing estimated price exposure: no standing estimate yet"
        blocks = [self._early_warning_block(w, as_of) for w in rows]
        effect_options = "".join(f"<option value='{k}'>{esc(v)}</option>" for k, v in _EFFECT_AR.items())
        body = f"""
<h1>Early warning</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor shall warn the Project Manager at the earliest
opportunity of possible future events that could affect the
quality of the work, increase the Contract Price or delay the
execution of the Works. The Project Manager may require an
estimate of the expected effect on the Contract Price and the
completion date, to be provided as soon as reasonably possible
(GCC 35.1). Then cooperation on proposals to avoid or reduce the
effect and carrying out the Project Manager's resulting
instructions (GCC 35.2). Source: SPD Small Works Sep 2025 GCC 35
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
There is no default effect: choose the expected effect and record
everything as it happened, and write 0 in the estimate if there
is no expected price effect or delay.</p>
<p>{exposure_lines}</p>
<form method='get' action='/contracts/{contract_id}/early-warnings'>
<label>As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>Show</button></form>
{"".join(blocks) or "<p>no early warnings recorded yet.</p>"}
<div class='card'><h2>New early warning</h2>
<form method='post' action='/contracts/{contract_id}/early-warnings'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Expected effect *</label>
<select name='effect_kind' required><option value=''>— choose —</option>{effect_options}</select></div>
<div><label>Date warned *</label>
<input name='warned_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Estimate requested (if requested)</label>
<input name='estimate_requested_date' placeholder='YYYY-MM-DD'></div>
<div><label>Description *</label><input name='description' required></div>
</div><button>Record warning</button></form></div>"""
        return page("Early warning", body)

    def _early_warning_block(self, w: dict[str, Any], as_of: date | None) -> str:
        standing = w["status"] == "standing"
        notes = []
        if w["estimate_requested_date"] and not w["estimate_date"]:
            if as_of is not None:
                waited = (as_of - date.fromisoformat(w["estimate_requested_date"])).days
                notes.append(
                    f"awaiting estimate since {esc(w['estimate_requested_date'])} —"
                    f" awaiting estimate {waited} days as of {as_of.isoformat()}"
                )
            else:
                notes.append(
                    f"awaiting estimate since {esc(w['estimate_requested_date'])} —"
                    " awaiting estimate (choose an as-of date to count the wait)"
                )
        estimate = "no estimate recorded"
        if w["estimate_date"]:
            estimate = (
                f"Estimate {esc(w['estimate_date'])}: price"
                f" effect <strong>{fmt(w['estimate_price_effect'])}"
                f" {esc(w['estimate_currency'])}</strong>, delay"
                f" {esc(w['estimate_delay_days'])} day(s)"
            )
        instruction = "no PM instruction recorded"
        if w["instruction_reference"]:
            instruction = f"PM instruction {esc(w['instruction_reference'])} {esc(w['instruction_date'])}"
        action = "cancel" if standing else "restore"
        label = "Cancel warning" if standing else "Restore warning"
        return f"""
<div class='card'><h2>{esc(w["reference"])}</h2>
<p>Status: <strong>{"standing" if standing else "cancelled"}</strong><br>
{esc(_EFFECT_AR.get(w["effect_kind"], w["effect_kind"]))} |
Warned: {esc(w["warned_date"])}<br>
{esc(w["description"])}<br>
{estimate}<br>{instruction}<br>
{"<br>".join(notes)}</p>
<form method='post' action='/early-warnings/{w["id"]}/estimate'>
<input name='estimate_date' placeholder='Estimate date YYYY-MM-DD' required>
<input name='estimate_price_effect' placeholder='Price effect (0 if none)' required>
<input name='estimate_currency' placeholder='Currency' required>
<input name='estimate_delay_days' placeholder='Delay days (0 if none)' required>
<button class='secondary'>Record estimate</button></form>
<form method='post' action='/early-warnings/{w["id"]}/withdraw-estimate'>
<input name='reason' placeholder='withdrawal reason' required>
<button class='secondary'>Withdraw estimate</button></form>
<form method='post' action='/early-warnings/{w["id"]}/instruction'>
<input name='instruction_reference' placeholder='Instruction reference' required>
<input name='instruction_date' placeholder='Instruction date YYYY-MM-DD' required>
<button class='secondary'>Record instruction</button></form>
<form method='post' action='/early-warnings/{w["id"]}/withdraw-instruction'>
<input name='reason' placeholder='withdrawal reason' required>
<button class='secondary'>Withdraw instruction</button></form>
<form method='post' action='/early-warnings/{w["id"]}/correct'>
<input name='description' value='{esc(w["description"])}' required>
<input name='reason' placeholder='correction reason' required>
<button class='secondary'>Correct description</button></form>
<form method='post' action='/early-warnings/{w["id"]}/{action}'>
<input name='reason' placeholder='written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(w["history"])}</small></p></div>"""

    def create_early_warning(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_early_warning(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/early-warnings")
        self.store.audit(contract_id, "early_warning", fields["reference"])
        return redirect(f"/contracts/{contract_id}/early-warnings")

    def early_warning_action(self, warning_id: int, form: Form, action: str) -> Response:
        row = self.store.get_early_warning(warning_id)
        if not row:
            return error_page(["early warning not found"], status=404)
        try:
            if action == "estimate":
                fields = {
                    k: _first(form, k)
                    for k in (
                        "estimate_date",
                        "estimate_price_effect",
                        "estimate_currency",
                        "estimate_delay_days",
                    )
                }
                self.store.record_early_warning_estimate(warning_id, fields)
            elif action == "withdraw-estimate":
                self.store.withdraw_early_warning_estimate(warning_id, {"reason": _first(form, "reason")})
            elif action == "instruction":
                fields = {k: _first(form, k) for k in ("instruction_reference", "instruction_date")}
                self.store.record_early_warning_instruction(warning_id, fields)
            elif action == "withdraw-instruction":
                self.store.withdraw_early_warning_instruction(warning_id, {"reason": _first(form, "reason")})
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("description", "reason")}
                self.store.correct_early_warning(warning_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown early warning action {action}"], status=404)
                self.store.set_early_warning_status(warning_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/early-warnings")
        self.store.audit(row["contract_id"], f"early_warning_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/early-warnings")
