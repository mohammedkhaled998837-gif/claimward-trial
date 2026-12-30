"""Insurance register page (SPD GCC 13.1)."""

from __future__ import annotations

import csv
import io
from datetime import date
from decimal import Decimal
from typing import Any

from ..money import ZERO, fmt
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

EVENT_LABELS = {
    "works": "Works, Plant and Materials",
    "equipment": "Equipment",
    "property": "other property",
    "injury": "personal injury or death",
    "other": "other named event",
}


class InsuranceMixin(PageHost):
    def insurance_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_insurance_policies(contract_id)
        defects_end = self.store.insurance_defects_end(contract_id)
        as_of_raw = _first(query, "as_of").strip()
        as_of = None
        if as_of_raw:
            try:
                as_of = date.fromisoformat(as_of_raw)
            except ValueError:
                return error_page([f"as_of {as_of_raw} is not a YYYY-MM-DD date"], status=400)
        standing = [r for r in rows if r["status"] == "standing"]
        covered = {r["event_kind"] for r in standing}
        missing = [EVENT_LABELS[k] for k in ("works", "equipment", "property", "injury") if k not in covered]
        totals: dict[tuple[str, str], Decimal] = {}
        for r in standing:
            key = (r["event_kind"], r["currency"])
            totals[key] = totals.get(key, ZERO) + Decimal(r["amount"])
        totals_html = "".join(
            f"<tr><td>{esc(EVENT_LABELS[kind])}</td><td>{esc(currency)}</td><td class='num'>{fmt(total)}</td></tr>"
            for (kind, currency), total in sorted(totals.items())
        )
        if defects_end is None:
            defects_note = (
                "Defects Liability Period end is not calculated: no completion certificate "
                "date is recorded on a certified final claim, so nothing is assumed."
            )
        else:
            defects_note = (
                f"Defects Liability Period ends {defects_end.isoformat()} "
                "(completion certificate + recorded defects period); GCC 13.1 cover runs to that date."
            )
        blocks = []
        for r in rows:
            notes = []
            if r["joint_names"] != "yes":
                notes.append("not in joint names of Employer and Contractor")
            if r["delivered_date"] < r["start_date"]:
                notes.append("delivered before the Start Date")
            else:
                notes.append(
                    f"delivered {r['delivered_date']} and Start Date {r['start_date']} — "
                    "delivered not before the Start Date (GCC 13.1: before the Start Date)"
                )
            if not r["approval_date"]:
                notes.append("not yet approved by the Project Manager")
            elif r["approval_date"] < r["start_date"]:
                notes.append("approved before the Start Date")
            else:
                notes.append(
                    f"approved {r['approval_date']} and Start Date {r['start_date']} — approved not before the Start Date"
                )
            if defects_end is not None:
                cover_to = date.fromisoformat(r["cover_to"])
                if cover_to < defects_end:
                    notes.append(
                        f"cover ends {r['cover_to']} before the defects period end {defects_end.isoformat()} "
                        f"by {(defects_end - cover_to).days} days — {(defects_end - cover_to).days} days short"
                    )
                else:
                    notes.append("cover reaches the defects period end")
            if as_of is not None and r["status"] == "standing" and date.fromisoformat(r["cover_to"]) < as_of:
                notes.append(f"expired as of {as_of.isoformat()}")
            status = "standing" if r["status"] == "standing" else "cancelled with reason"
            action = "cancel" if r["status"] == "standing" else "restore"
            action_label = "Cancel" if action == "cancel" else "Restore"
            event_label = EVENT_LABELS[r["event_kind"]]
            if r["other_event"]:
                event_label += f": {r['other_event']}"
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>{esc(event_label)} | Insurer: {esc(r["insurer"])} |
Status: <strong>{status}</strong></p>
<p>Amount: <span class='num'>{fmt(r["amount"])}</span> {esc(r["currency"])} |
Deductible: <span class='num'>{fmt(r["deductible"])}</span> |
Cover: {esc(r["cover_from"])} ← {esc(r["cover_to"])} |
Delivered: {esc(r["delivered_date"])} |
PM approval: {esc(r["approval_date"] or "—")} |
Start Date: {esc(r["start_date"])}</p>
<p>{"<br>".join(esc(n) for n in notes)}</p>
<form method='post' action='/insurance/{r["id"]}/correct'>
<div class='grid'>
<div><label>Amount *</label><input name='amount' value='{esc(r["amount"])}' required></div>
<div><label>Deductible *</label><input name='deductible' value='{esc(r["deductible"])}' required></div>
<div><label>Cover to *</label><input name='cover_to' value='{esc(r["cover_to"])}' required></div>
<div><label>Approval date</label><input name='approval_date' value='{esc(r["approval_date"])}'></div>
<div><label>Reason *</label><input name='reason' required></div>
</div><button class='secondary'>Correct</button></form>
<form method='post' action='/insurance/{r["id"]}/{action}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(r["history"])}</small></p></div>""")
        missing_html = (
            "<p>GCC 13.1 events with no standing policy: " + "; ".join(esc(m) for m in missing) + "</p>"
            if missing
            else "<p>all four GCC 13.1 events have standing policies.</p>"
        )
        claims = self.store.list_insurance_claims(contract_id)
        claim_totals = self.store.insurance_claim_totals(contract_id)
        policy_by_ref = {r["reference"]: r for r in rows}
        state_labels = {
            "open": "open",
            "fully recovered": "fully recovered",
            "cancelled": "cancelled with reason",
        }
        claim_blocks = []
        for c in claims:
            policy = policy_by_ref.get(c["policy_reference"], {})
            if c["status"] == "standing":
                forms = f"""
<form method='post' action='/insurance-claims/{c["id"]}/recovery'>
<input name='amount' placeholder='Recovery amount' required>
<input name='recovery_date' placeholder='YYYY-MM-DD' required>
<button class='secondary'>Record recovery</button></form>
<form method='post' action='/insurance-claims/{c["id"]}/correct'>
<input name='claimed_amount' placeholder='Corrected claimed amount' required>
<input name='reason' placeholder='Reason for correction' required>
<button class='secondary'>Correct</button></form>
<form method='post' action='/insurance-claims/{c["id"]}/cancel'>
<input name='reason' placeholder='Reason for cancellation' required>
<button class='secondary'>Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/insurance-claims/{c["id"]}/restore'>
<input name='reason' placeholder='Reason for restore' required>
<button class='secondary'>Restore</button></form>"""
            claim_blocks.append(f"""
<div class='card'><h3>{esc(c["reference"])}</h3>
<p>Policy: {esc(c["policy_reference"])} |
Incident: {esc(c["incident_date"])} |
Notified: {esc(c["notified_date"])} |
State: <strong>{esc(state_labels[c["state"]])}</strong></p>
<p>{esc(c["description"])}</p>
<p>Claimed: <span class='num'>{fmt(c["claimed_amount"])}</span> {esc(c["currency"])} |
Recovered: <span class='num'>{fmt(c["recovered_amount"])}</span> |
Outstanding: <span class='num'>{fmt(c["outstanding"])}</span> |
Policy amount: <span class='num'>{fmt(policy.get("amount", "0"))}</span> |
Deductible: <span class='num'>{fmt(policy.get("deductible", "0"))}</span></p>
{forms}
<p><small>{esc(c["history"])}</small></p></div>""")
        totals_rows = "".join(
            f"<tr><td>{esc(cur)}</td><td class='num'>{fmt(v['claimed'])}</td>"
            f"<td class='num'>{fmt(v['recovered'])}</td><td class='num'>{fmt(v['outstanding'])}</td>"
            f"<td>{esc(', '.join(v['open_refs']) or '—')}</td></tr>"
            for cur, v in sorted(claim_totals.items())
        )
        claims_html = f"""
<div class='card'><h2>Insurance claims</h2>
<p>Each claim is recorded against a recorded standing policy, in
the policy currency, and recoveries are recorded in parts as
received, and outstanding = claimed − recovered. No notification
deadline, deductible application or settlement rule is invented:
the policy amount and deductible are shown beside the claim, and
what the insurer pays is recorded as received. A recovery above
the outstanding amount is rejected by name so money is not
counted twice, and correcting the claim below the recovered
amount is rejected by name.</p>
<table><tr><th>Currency</th><th>Claimed</th><th>Recovered</th>
<th>Outstanding</th><th>Open</th></tr>
{totals_rows or "<tr><td colspan='5'>no standing claims yet</td></tr>"}</table>
<p><a href='/contracts/{contract_id}/insurance-claims.csv'>Export CSV</a></p>
{"".join(claim_blocks) or "<p>no claims recorded yet.</p>"}
<h3>New claim</h3>
<form method='post' action='/contracts/{contract_id}/insurance-claims'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Policy reference *</label><input name='policy_reference' required></div>
<div><label>Incident date *</label><input name='incident_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Notified date *</label><input name='notified_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Description *</label><input name='description' required></div>
<div><label>Claimed amount *</label><input name='claimed_amount' required></div>
</div><button>Record claim</button></form></div>"""
        options = "".join(f"<option value='{k}'>{esc(v)}</option>" for k, v in EVENT_LABELS.items())
        body = f"""
<h1>Insurance</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Insurance in the joint names of the Employer and Contractor
from the Start Date to the end of the Defects Liability Period,
in the amounts and deductibles in the Particular Conditions, for
the four GCC 13.1 events, and the policies and certificates are
delivered to the Project Manager for approval before the Start
Date. Record each policy as issued; delivery or approval on or
after the Start Date is a recorded fact that is named, not
rejected or backdated. Changing the terms of insurance without
the Project Manager's approval is prohibited (GCC 13.3) —
correction here is with a written reason and the record is kept.
Source: World Bank SPD Small Works GCC 13.1-13.4
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<p>{esc(defects_note)}</p>
{missing_html}
<div class='card'><h2>Standing totals</h2>
<table><tr><th>Event</th><th>Currency</th><th>Amount</th></tr>
{totals_html or "<tr><td colspan='3'>no standing policies yet</td></tr>"}</table>
<form method='get' action='/contracts/{contract_id}/insurance'>
<label>As of</label>
<input name='as_of' placeholder='YYYY-MM-DD' value='{esc(as_of_raw)}'>
<button class='secondary'>Show</button></form></div>
{"".join(blocks) or "<p>no policies recorded yet.</p>"}
{claims_html}
<div class='card'><h2>New policy</h2>
<form method='post' action='/contracts/{contract_id}/insurance'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Event *</label><select name='event_kind' required>
<option value=''>choose</option>{options}</select></div>
<div><label>Other event</label><input name='other_event'></div>
<div><label>Insurer *</label><input name='insurer' required></div>
<div><label>Joint names *</label><select name='joint_names' required>
<option value=''>choose</option><option value='yes'>yes</option>
<option value='no'>no</option></select></div>
<div><label>Amount *</label><input name='amount' required></div>
<div><label>Deductible * (write 0 if none)</label><input name='deductible' required></div>
<div><label>Currency *</label><input name='currency' required></div>
<div><label>Cover from *</label><input name='cover_from' placeholder='YYYY-MM-DD' required></div>
<div><label>Cover to *</label><input name='cover_to' placeholder='YYYY-MM-DD' required></div>
<div><label>Delivered *</label><input name='delivered_date' placeholder='YYYY-MM-DD' required></div>
<div><label>PM approval</label><input name='approval_date' placeholder='YYYY-MM-DD'></div>
<div><label>Start Date *</label><input name='start_date' placeholder='YYYY-MM-DD' required></div>
</div><button>Record policy</button></form></div>"""
        return page("Insurance", body)

    def create_insurance_policy(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        keys = (
            "reference",
            "event_kind",
            "other_event",
            "insurer",
            "joint_names",
            "amount",
            "deductible",
            "currency",
            "cover_from",
            "cover_to",
            "delivered_date",
            "approval_date",
            "start_date",
        )
        fields: dict[str, Any] = {k: _first(form, k) for k in keys}
        try:
            self.store.create_insurance_policy(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/insurance")
        self.store.audit(contract_id, "insurance_policy", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/insurance")

    def insurance_action(self, policy_id: int, form: Form, action: str) -> Response:
        row = self.store.get_insurance_policy(policy_id)
        if not row:
            return error_page(["insurance policy not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("amount", "deductible", "cover_to", "approval_date", "reason")}
                self.store.correct_insurance_policy(policy_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown insurance action {action}"], status=404)
                self.store.set_insurance_policy_status(policy_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/insurance")
        self.store.audit(row["contract_id"], f"insurance_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/insurance")

    def create_insurance_claim(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        keys = (
            "reference",
            "policy_reference",
            "incident_date",
            "notified_date",
            "description",
            "claimed_amount",
        )
        fields: dict[str, Any] = {k: _first(form, k) for k in keys}
        try:
            self.store.create_insurance_claim(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/insurance")
        self.store.audit(contract_id, "insurance_claim", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/insurance")

    def insurance_claim_action(self, claim_id: int, form: Form, action: str) -> Response:
        row = self.store.get_insurance_claim(claim_id)
        if not row:
            return error_page(["insurance claim not found"], status=404)
        try:
            if action == "recovery":
                fields = {k: _first(form, k) for k in ("amount", "recovery_date")}
                self.store.record_insurance_recovery(claim_id, fields)
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("claimed_amount", "reason")}
                self.store.correct_insurance_claim(claim_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown insurance claim action {action}"], status=404)
                self.store.set_insurance_claim_status(claim_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/insurance")
        self.store.audit(row["contract_id"], f"insurance_claim_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/insurance")

    def insurance_claims_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "reference",
                "policy_reference",
                "incident_date",
                "notified_date",
                "description",
                "claimed_amount",
                "recovered_amount",
                "outstanding",
                "currency",
                "state",
                "status",
            ]
        )
        for c in self.store.list_insurance_claims(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(c["reference"]),
                    _safe_csv_cell(c["policy_reference"]),
                    c["incident_date"],
                    c["notified_date"],
                    _safe_csv_cell(c["description"]),
                    c["claimed_amount"],
                    c["recovered_amount"],
                    str(c["outstanding"]),
                    _safe_csv_cell(c["currency"]),
                    c["state"],
                    c["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=insurance-claims-{contract_id}.csv"},
        )
