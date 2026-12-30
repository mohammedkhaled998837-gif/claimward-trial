"""Contractor design parts register page (SPD GCC 15.1-15.2)."""

from __future__ import annotations

from typing import Any

from ..store_design_parts import CONSIDERATIONS, DESIGN_BASES, design_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "part",
    "specification_reference",
    "drawings_reference",
    "design_basis",
    "climate_stated",
    "climate_clause",
    "access_stated",
    "access_clause",
    "hazards_stated",
    "hazards_clause",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _consideration_inputs(prefix: str = "") -> str:
    blocks = []
    for key, label in CONSIDERATIONS.items():
        blocks.append(
            f"<div><label>{esc(label)} — stated in Specification? *</label>"
            f"<select name='{prefix}{key}_stated'>"
            "<option value=''>choose</option>"
            "<option value='yes'>stated</option>"
            "<option value='no'>not stated</option></select></div>"
            f"<div><label>Specification clause</label>"
            f"<input name='{prefix}{key}_clause'></div>"
        )
    return "".join(blocks)


class DesignPartsMixin(PageHost):
    def design_parts_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_design_parts(contract_id)
        totals = self.store.design_part_totals(contract_id)
        blocks = [self._design_block(row) for row in rows]
        body = f"""
<h1>Contractor design parts</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor constructs and installs the Works in accordance
with the Specification and Drawings (GCC 15.1). If the Contract
specifies that the Contractor shall design any part of the
permanent Works, the Contractor shall take into account the
Employer's requirements which may include, if stated in the
Specification: (a) designing structural elements taking into
account climate change, (b) universal access, (c) incremental
risks of public exposure to operational accidents or natural
hazards, including extreme weather (GCC 15.2). Each consideration
is chosen explicitly as stated or not, a stated one must have its
Specification clause named, and no consideration is invented.
Source: World Bank SPD Small Works GCC 15.1-15.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall construct and install the Works in
accordance with the Specification and Drawings. If the Contract
specifies that the Contractor shall design any part of the
permanent Works, the Contractor shall take into account the
Employer's requirements which may include, if stated in the
Specification, climate change, universal access and incremental
public-exposure risks.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Design parts</th>
<th>Construct-only</th><th>Climate</th>
<th>Access</th><th>Hazards</th>
<th>With considerations</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["design_parts"]}</td>
<td class='num'>{totals["construct_only"]}</td>
<td class='num'>{totals["climate"]}</td>
<td class='num'>{totals["access"]}</td>
<td class='num'>{totals["hazards"]}</td>
<td class='num'>{totals["with_considerations"]}</td></tr></table></div>
{"".join(blocks) or "<p>no design parts yet.</p>"}
<div class='card'><h2>New design part</h2>
<form method='post' action='/contracts/{contract_id}/design-parts'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Part *</label><input name='part' required></div>
<div><label>Specification reference *</label>
<input name='specification_reference' required></div>
<div><label>Drawings reference *</label>
<input name='drawings_reference' required></div>
<div><label>Design basis *</label>
<select name='design_basis' required>
<option value=''>choose</option>{_options(DESIGN_BASES)}
</select></div>
{_consideration_inputs()}
</div>
<button>Record design part</button></form></div>"""
        return page("Contractor design parts", body)

    def _design_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>Part {esc(row["reference"])} — {esc(row["part"])}</h2>
<p>{esc(row["specification_reference"])} | {esc(row["drawings_reference"])}<br>
Basis: {esc(DESIGN_BASES[row["design_basis"]])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(design_standing(row))}</strong></p>
<form method='post' action='/design-parts/{row["id"]}/correct'>
<div class='grid'>
{_consideration_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct considerations</button></form>
<form method='post' action='/design-parts/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_design_part(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_design_part(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/design-parts")
        self.store.audit(contract_id, "design_part", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/design-parts")

    def design_part_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_design_part(entry_id)
        if not row:
            return error_page(["design part entry not found"], status=404)
        try:
            if action == "correct":
                fields = {
                    k: _first(form, k)
                    for k in (
                        "climate_stated",
                        "climate_clause",
                        "access_stated",
                        "access_clause",
                        "hazards_stated",
                        "hazards_clause",
                        "reason",
                    )
                }
                self.store.correct_design_part(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_design_part_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown design part action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/design-parts")
        self.store.audit(row["contract_id"], f"design_part_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/design-parts")
