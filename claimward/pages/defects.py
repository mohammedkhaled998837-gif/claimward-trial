"""Defect notices register (SPD GCC 38/39.1/50.2)."""

from __future__ import annotations

from typing import Any

from ..domain import defects_period_end
from ..money import fmt
from ..store_defects import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect


class DefectsMixin(PageHost):
    def _defects_end(self, contract_id: int) -> str:
        contract = self.store.get_contract(contract_id)
        finals = [
            c
            for c in self.store.list_claims(contract_id)
            if c["is_final"] == 1 and c["status"] == "certified" and c.get("completion_certificate_date")
        ]
        if not finals or not contract:
            return ""
        end = defects_period_end(contract, finals[-1]["completion_certificate_date"])
        return end.isoformat() if end else ""

    def defects_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        notices = self.store.list_defect_notices(contract_id)
        open_notices = [d for d in notices if d["status"] == "notified"]
        end = self._defects_end(contract_id)
        extension = ""
        if open_notices:
            names = ", ".join(d["number"] for d in open_notices)
            extension = (
                "<p class='warn'>Defects liability period extended "
                f"while notified defect(s) {esc(names)} stand "
                "unrepaired (GCC 38)"
                + (f"; its recorded end was {esc(end)}" if end else "")
                + ". The second retention half stays blocked until "
                "the Project Manager certifies every notified defect "
                "corrected, or the uncorrected cost is assessed and "
                "deducted as a named line (GCC 50.2 and 39.1).</p>"
            )
        elif end:
            extension = f"<p>Defects liability period ends {esc(end)}, and no notified defect stands open.</p>"
        blocks = []
        for d in notices:
            status_label = {
                "notified": "notified, unrepaired",
                "certified": "repaired, PM certified",
                "withdrawn": "withdrawn with reason",
            }[d["status"]]
            cost_line = ""
            if d["assessed_cost"]:
                cost_line = (
                    f"<br>Assessed uncorrected cost: "
                    f"<span class='num'>{fmt(d['assessed_cost'])}</span> "
                    f"{esc(contract['currency'])} on "
                    f"{esc(d['assessed_cost_date'])} — "
                    f"{esc(d['assessed_cost_reason'])} (a named "
                    "deduction line on the retention-release claim, "
                    "GCC 39.1)"
                )
            forms = ""
            if d["status"] == "notified":
                forms = f"""
<form method='post' action='/defects/{d["id"]}/certify'>
<input name='repaired_date' placeholder='Repair date YYYY-MM-DD' required>
<input name='pm_certified_date' placeholder='PM certified YYYY-MM-DD' required>
<input name='pm_certificate_reference' placeholder='PM certificate reference' required>
<button>Record repair + PM certification</button></form>
<form method='post' action='/defects/{d["id"]}/assess-cost'>
<input name='assessed_cost' placeholder='Assessed cost' required>
<input name='assessed_cost_date' placeholder='Assessment date YYYY-MM-DD' required>
<input name='assessed_cost_reason' placeholder='Assessment reason/reference' required>
<button>Assess uncorrected cost (GCC 39.1)</button></form>
<form method='post' action='/defects/{d["id"]}/withdraw'>
<input name='reason' placeholder='Withdrawal reason' required>
<button class='secondary'>Withdraw notice</button></form>"""
                if d["assessed_cost"]:
                    forms += f"""
<form method='post' action='/defects/{d["id"]}/clear-cost'>
<input name='reason' placeholder='Reason to clear the assessment' required>
<button class='secondary'>Clear assessed cost</button></form>"""
            elif d["status"] == "certified":
                forms = f"""
<form method='post' action='/defects/{d["id"]}/reopen'>
<input name='reason' placeholder='New fact' required>
<button class='secondary'>Reopen certification</button></form>"""
            else:
                forms = f"""
<form method='post' action='/defects/{d["id"]}/restore'>
<input name='reason' placeholder='Restore reason' required>
<button class='secondary'>Restore notice</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(d["number"])} — {esc(d["description"])}</h2>
<p>Status: <strong>{status_label}</strong><br>
Notice: {esc(d["notice_date"])}
{f"({esc(d['notice_reference'])})" if d["notice_reference"] else ""}
| Repair deadline: {esc(d["repair_deadline"])}
{f"<br>Repaired: {esc(d['repaired_date'])} | PM certified: {esc(d['pm_certified_date'])} ({esc(d['pm_certificate_reference'])})" if d["repaired_date"] else ""}
{cost_line}</p>
{forms}
<p><small>{esc(d["history"])}</small></p></div>""")
        body = f"""
<h1>Defect notices</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Project Manager notifies defects before the end of the
Defects Liability Period and the Contractor repairs them by
the time stated in the notice; the period is extended while
a notified defect stands, and the second retention half is
released only after the period and certification that every
notified defect is corrected. A defect not repaired in time
has its cost assessed by the Project Manager and deducted as
a named line. Sources: SPD GCC 38, 39.1 and 50.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
No default value: every date, deadline and amount comes from
the PM notice/assessment in your hand.</p>
{extension}
{"".join(blocks) or "<p>No defect notices recorded yet.</p>"}
<div class='card'><h2>New defect notice</h2>
<form method='post' action='/contracts/{contract_id}/defects'>
<div class='grid'>
<div><label>Number *</label><input name='number' required></div>
<div><label>Description *</label><input name='description' required></div>
<div><label>Notice date *</label>
<input name='notice_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Repair deadline *</label>
<input name='repair_deadline' placeholder='YYYY-MM-DD' required></div>
<div><label>Notice reference</label>
<input name='notice_reference'></div>
</div><button>Record defect notice</button></form></div>"""
        return page("Defect notices", body)

    def _defect_redirect(self, defect_id: int) -> Response:
        defect = self.store.get_defect_notice(defect_id)
        if not defect:
            return error_page(["defect notice not found"], status=404)
        return redirect(f"/contracts/{defect['contract_id']}/defects")

    def create_defect_notice(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_defect_notice(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/defects")
        self.store.audit(contract_id, "defect_notice", f"{fields['number']} {fields['notice_date']}")
        return redirect(f"/contracts/{contract_id}/defects")

    def defect_action(self, defect_id: int, form: Form, action: str) -> Response:
        defect = self.store.get_defect_notice(defect_id)
        if not defect:
            return error_page(["defect notice not found"], status=404)
        try:
            if action == "certify":
                self.store.certify_defect_corrected(
                    defect_id,
                    {k: _first(form, k) for k in ("repaired_date", "pm_certified_date", "pm_certificate_reference")},
                )
            elif action == "assess-cost":
                self.store.assess_defect_cost(
                    defect_id,
                    {k: _first(form, k) for k in ("assessed_cost", "assessed_cost_reason", "assessed_cost_date")},
                )
            elif action == "clear-cost":
                self.store.clear_defect_cost(defect_id, _first(form, "reason"))
            elif action == "reopen":
                self.store.set_defect_notice_status(defect_id, "notified", _first(form, "reason"))
            elif action == "restore":
                self.store.set_defect_notice_status(defect_id, "notified", _first(form, "reason"))
            elif action == "withdraw":
                self.store.set_defect_notice_status(defect_id, "withdrawn", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown defect action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{defect['contract_id']}/defects")
        self.store.audit(defect["contract_id"], f"defect_{action}", defect["number"])
        return self._defect_redirect(defect_id)
