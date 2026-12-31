"""Shared opening and entry-card mechanics for register pages.

Every register page opens the same way: the contract must exist,
and the as-of date the engineer chose (if any) must be a real date
or the page refuses by name and judges nothing.  Every entry card
ends the same way: the cancel/restore form with its written reason
and the preserved history.
"""

from __future__ import annotations

import csv
import io
from datetime import date
from typing import Any

from ..importing_table import parse_date
from .common import Response, Row, error_page, esc


def open_register_page(
    store: Any,
    contract_id: int,
    query: dict[str, str],
    slug: str,
    *,
    parse: bool = False,
) -> tuple[Row, date | None, str, Response | None]:
    """Contract and chosen as-of date, or the refusal page to return."""
    contract = store.get_contract(contract_id)
    if not contract:
        return {}, None, "", error_page(["contract not found"], status=404)
    raw_as_of = str(query.get("as_of") or "").strip()
    as_of: date | None = None
    if raw_as_of:
        if parse:
            try:
                as_of = date.fromisoformat(parse_date(raw_as_of, "as_of"))
            except ValueError as exc:
                return contract, None, raw_as_of, error_page([str(exc)], f"/contracts/{contract_id}/{slug}")
        else:
            try:
                as_of = date.fromisoformat(raw_as_of)
            except ValueError:
                return (
                    contract,
                    None,
                    raw_as_of,
                    error_page(
                        [f"as_of {raw_as_of!r} is not a YYYY-MM-DD date — refused"],
                        f"/contracts/{contract_id}/{slug}",
                    ),
                )
    return contract, as_of, raw_as_of, None


def open_contract_page(store: Any, contract_id: int) -> tuple[Row, Response | None]:
    """The contract, or the refusal page to return when there is none."""
    contract = store.get_contract(contract_id)
    if not contract:
        return {}, error_page(["contract not found"], status=404)
    return contract, None


def entry_card_tail(slug: str, row: Row, forms: list[str], cancel_label: str, restore_label: str) -> str:
    """Forms, cancel/restore-with-reason form and history ending a card."""
    action_name = "cancel" if row["status"] == "standing" else "restore"
    action_label = cancel_label if action_name == "cancel" else restore_label
    return f"""{"".join(forms)}
<form method='post' action='/{slug}/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""


COMPLIANCE_CORRECT_FIELDS = (
    "requirement",
    "compliance_status",
    "compliance_statement",
    "issues",
    "actions",
)


def compliance_entry_inputs() -> str:
    """Requirement, compliance status, statement, issues and actions inputs."""
    return """
<div><label>Requirement *</label>
<input name='requirement' required></div>
<div><label>Compliance status *</label>
<select name='compliance_status' required>
<option value=''>choose</option>
<option value='compliant'>compliant</option>
<option value='issues'>issues</option>
</select></div>
<div><label>Statement of compliance</label>
<input name='compliance_statement'></div>
<div><label>Issues</label>
<input name='issues'></div>
<div><label>Actions taken (or to be taken)</label>
<input name='actions'></div>"""


def practice_select() -> str:
    """The Appendix A practice choice, chosen explicitly."""
    return """<div><label>Practice *</label>
<select name='practice' required>
<option value=''>choose</option>
<option value='corrupt'>corrupt</option>
<option value='fraudulent'>fraudulent</option>
<option value='collusive'>collusive</option>
<option value='coercive'>coercive</option>
<option value='obstructive'>obstructive</option>
</select></div>"""


def incident_inputs(label: str) -> str:
    """Incident state, date, description and action inputs."""
    return f"""<div><label>{label} *</label>
<select name='incident_state' required>
<option value=''>choose</option>
<option value='none'>none recorded</option>
<option value='occurred'>occurred</option>
</select></div>
<div><label>Incident date</label>
<input name='incident_date' type='date'></div>
<div><label>Incident description</label>
<input name='incident_description'></div>
<div><label>Action taken</label>
<input name='incident_action'></div>"""


def review_inputs() -> str:
    """Review state, date and result inputs."""
    return """<div><label>Review state *</label>
<select name='review_state' required>
<option value=''>choose</option>
<option value='reviewed'>reviewed</option>
<option value='not_yet'>not yet reviewed</option></select></div>
<div><label>Review date</label>
<input name='review_date' type='date'></div>
<div><label>Review result</label>
<input name='review_result'></div>"""


def vehicle_incident_inputs(vehicle_field: str, vehicle_label: str, not_yet_label: str) -> str:
    """Incident date, vehicle, location, damage, cause and follow-up inputs."""
    return f"""
<div><label>Incident date *</label>
<input name='incident_date' required></div>
<div><label>{vehicle_label} *</label>
<input name='{vehicle_field}' required></div>
<div><label>Location *</label>
<input name='location' required></div>
<div><label>Damage *</label>
<input name='damage' required></div>
<div><label>Cause *</label>
<input name='cause' required></div>
<div><label>Follow-up state *</label>
<select name='follow_up_state' required>
<option value=''>choose</option>
<option value='done'>done</option>
<option value='not_yet'>{not_yet_label}</option>
</select></div>
<div><label>Follow-up</label>
<input name='follow_up'></div>"""


def withdraw_form(slug: str, row: Row, action: str, label: str) -> str:
    """Withdraw/restore form with its written reason."""
    return f"""
<form method='post' action='/{slug}/{row["id"]}/{action}'>
<input name='reason' placeholder='Reason for withdrawal' required>
<button class='secondary'>{label}</button></form>"""


def open_as_of_text_page(store: Any, contract_id: int, query: dict[str, str]) -> tuple[Row, str, Response | None]:
    """Contract and chosen as-of text, or the refusal page to return."""
    contract = store.get_contract(contract_id)
    if not contract:
        return {}, "", error_page(["contract not found"], status=404)
    as_of = (query.get("as_of") or "").strip()
    if as_of:
        try:
            date.fromisoformat(as_of)
        except ValueError:
            return contract, as_of, error_page([f"as_of {as_of!r} must be a date YYYY-MM-DD — nothing was judged"])
    return contract, as_of, None


def csv_open(store: Any, contract_id: int) -> tuple[Any, Any, Response | None]:
    """CSV writer for a contract export, or the refusal page to return."""
    if not store.get_contract(contract_id):
        return None, None, error_page(["contract not found"], status=404)
    out = io.StringIO()
    return out, csv.writer(out), None
