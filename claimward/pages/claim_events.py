"""Split from web.py without behavior change."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation, Overflow
from typing import Any

from ..domain import (
    notice_statement,
    prolongation_totals,
)
from ..money import fmt
from .common import Form, PageHost, Response, _first, _select, error_page, esc, page, redirect


class ClaimEventsMixin(PageHost):
    def claim_events_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        blocks = []
        for ev in self.store.list_claim_events(contract_id):
            # A bad date already stored (legacy row) is a named error
            # on that card, never a crashed register.
            bad_dates = []
            for field in ("event_start", "event_end", "notice_date", "decision_date"):
                value = str(ev[field] or "").strip()
                if value:
                    try:
                        date.fromisoformat(value)
                    except ValueError:
                        bad_dates.append(f"{field}={value!r}")
            bad_html = (
                f"<p class='err'>invalid stored date(s) on "
                f"{esc(ev['number'])}: {esc(', '.join(bad_dates))} — "
                "shown as stored, the rest of the register is "
                "unaffected; correct the record, no figure is "
                "invented for it.</p>"
                if bad_dates
                else ""
            )
            try:
                totals = prolongation_totals(ev["lines"], contract["rounding_rule"])
                totals_html = (
                    f"claimed <span class='num'>"
                    f"{fmt(totals['claimed'])}</span> | assessed "
                    f"<span class='num'>{fmt(totals['assessed'])}</span>"
                    f" | difference <span class='num'>"
                    f"{fmt(totals['difference'])}</span> "
                    f"{esc(contract['currency'])}"
                )
            except (ValueError, InvalidOperation, Overflow) as exc:
                totals_html = f"invalid stored prolongation line on {esc(ev['number'])}: {esc(exc)}"
            notice = ""
            if ev["notice_date"] and ev["notice_window_days"] and not bad_dates:
                notice = notice_statement(
                    ev["event_start"], ev["notice_date"], ev["notice_window_days"], "elapsed-days"
                )

            def safe_fmt(value: Decimal | int | str | None) -> str:
                try:
                    return fmt(value)
                except InvalidOperation:
                    return f"{esc(value)} (invalid)"

            lines = "".join(
                f"<tr><td>{esc(line['description_ar'])} {esc(line['description_en'])}</td>"
                f"<td class='num'>{safe_fmt(line['quantity'])}</td>"
                f"<td class='num'>{safe_fmt(line['rate'])}</td>"
                f"<td class='num'>{safe_fmt(line['assessed_quantity'])}</td>"
                f"<td class='num'>{safe_fmt(line['assessed_rate'])}</td>"
                f"<td>{esc(line['assessed_basis'])}</td>"
                f"<td>{esc(line['evidence_reference'])}</td></tr>"
                for line in ev["lines"]
            )
            blocks.append(f"""
<div class='card'><h2>{esc(ev["number"])} — {esc(ev["title_ar"])}
{esc(ev["title_en"])}</h2>
{bad_html}
<p>Cause: {esc(ev["cause"])} | Event:
{esc(ev["event_start"])} → {esc(ev["event_end"])}<br>
Notice: {esc(ev["notice_date"])} ({esc(ev["notice_reference"])})
— {esc(notice)}<br>
EOT: claimed {esc(ev["eot_days_claimed"])} days,
granted {esc(ev["eot_days_granted"])} days |
Status: {esc(ev["status"])} {esc(ev["decision"])}
{esc(ev["decision_reference"])} |
Decision date: {esc(ev["decision_date"] or "—")}<br>
Prolongation: {totals_html}
— the columns are never merged, and only the certified amount
enters the claim money as a line named with the claim number
(certified {esc(ev["certified_amount"] or "—")} in claim
{esc(ev["certified_in_claim"] or "—")}).</p>
<table><tr><th>Line</th><th>Qty</th><th>Rate</th>
<th>Assessed qty</th><th>Assessed rate</th><th>Assessment basis</th>
<th>Evidence</th></tr>{lines}</table>
<form method='post' action='/claim-events/{ev["id"]}/lines'>
<input name='description_ar' placeholder='Description AR' required>
<input name='description_en' placeholder='Description EN'>
<input name='quantity' placeholder='Quantity' required>
<input name='rate' placeholder='Rate' required>
<input name='assessed_quantity' placeholder='Assessed quantity' required>
<input name='assessed_rate' placeholder='Assessed rate' required>
<input name='assessed_basis' placeholder='Assessment basis' required>
<input name='evidence_reference' placeholder='Evidence reference' required>
<label><input type='checkbox' name='confirm_sanity' value='1'>
I confirm the value even if it is more than 10 times the contract — confirm over 10x</label>
<button>Add prolongation line</button></form>
<form method='post' action='/claim-events/{ev["id"]}/decide'>
{_select("decision", [("granted", "granted"), ("partly", "partly"), ("rejected", "rejected")])}
<input name='eot_days_granted' placeholder='Granted days' required>
<input name='decision_date' placeholder='YYYY-MM-DD' required>
<input name='decision_reference' placeholder='Decision reference' required>
<input name='certified_amount' placeholder='Certified amount'>
<input name='certified_in_claim' placeholder='In claim number'>
<input name='certified_override_reason'
 placeholder='Named reason if the certified amount is higher than the assessed amount'>
<input name='eot_override_reason'
 placeholder='Named reason if the granted days are higher than the claimed days'>
<button>Record decision</button></form>
<form method='post' action='/claim-events/{ev["id"]}/withdraw'>
<input name='reason' placeholder='Withdrawal reason' required>
<button class='secondary'>Withdraw with a reason</button></form>
<form method='post' action='/claim-events/{ev["id"]}/reopen'>
<input name='reason' placeholder='New fact' required>
<button class='secondary'>Reopen</button></form>
<p><small>{esc(ev["history"])}</small></p></div>""")
        body = f"""
<h1>Claims &amp; prolongation register</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Notice and its deadline: the program computes the elapsed days
and says whether it is in time or late, and does not decide
entitlement. Sources: SPD GCC 46/44.5/51
and FAR 52.249-10(b) (written notice within 10 days in the FAR
clause — the number you enter from your contract is the one
computed). FAR limits for price differences: 52.216-2
and 52.216-4 the aggregate increase is capped at 10% of the
original unit price, and 52.216-4
no adjustment if the net change is less than 3% of the total
contract value; the limit is named when it is hit.</p>
{"".join(blocks) or "<p>No claim events recorded yet.</p>"}
<div class='card'><h2>New claim event</h2>
<form method='post' action='/contracts/{contract_id}/claim-events'>
<div class='grid'>
<div><label>Number *</label><input name='number' required></div>
<div><label>Title AR</label><input name='title_ar'></div>
<div><label>Title EN</label><input name='title_en'></div>
<div><label>Cause (from your list)</label><input name='cause'></div>
<div><label>Event start *</label>
<input name='event_start' placeholder='YYYY-MM-DD' required></div>
<div><label>Event end</label>
<input name='event_end' placeholder='YYYY-MM-DD'></div>
<div><label>Notice date</label>
<input name='notice_date' placeholder='YYYY-MM-DD'></div>
<div><label>Notice reference</label>
<input name='notice_reference'></div>
<div><label>Notice window days (from your contract)</label>
<input name='notice_window_days' inputmode='numeric'></div>
<div><label>EOT days claimed</label>
<input name='eot_days_claimed' inputmode='numeric'></div>
<div><label>Named rule if the notice is before the event
Notice-before-event rule (from your contract)</label>
<input name='notice_before_event_rule'></div>
</div><button>Record claim event</button></form></div>"""
        return page("Claims and prolongation", body)

    def create_claim_event(self, contract_id: int, form: Form) -> Response:
        fields: dict[str, Any] = {
            k: _first(form, k).strip()
            for k in (
                "number",
                "title_ar",
                "title_en",
                "cause",
                "event_start",
                "event_end",
                "notice_date",
                "notice_reference",
                "notice_before_event_rule",
            )
        }
        errors = []
        if not fields["number"]:
            errors.append("claim number is required")
        if not fields["event_start"]:
            errors.append("event start date is required")
        for k in ("notice_window_days", "eot_days_claimed"):
            v = _first(form, k).strip()
            fields[k] = int(v) if v.isdigit() else None
            if v and not v.isdigit():
                errors.append(f"{k}: whole days only")
        if errors:
            return error_page(errors, f"/contracts/{contract_id}/claim-events")
        try:
            self.store.create_claim_event(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/claim-events")
        return redirect(f"/contracts/{contract_id}/claim-events")

    def add_prolongation_line(self, event_id: int, form: Form) -> Response:
        ev = self.store.get_claim_event(event_id)
        if not ev:
            return error_page(["claim event not found"], status=404)
        fields = {
            k: _first(form, k).strip()
            for k in (
                "description_ar",
                "description_en",
                "quantity",
                "rate",
                "assessed_quantity",
                "assessed_rate",
                "assessed_basis",
                "evidence_reference",
                "confirm_sanity",
            )
        }
        contract = self.store.get_contract(ev["contract_id"])
        try:
            prolongation_totals([fields], contract["rounding_rule"])
        except (ValueError, InvalidOperation, Overflow) as exc:
            return error_page([str(exc)], f"/contracts/{ev['contract_id']}/claim-events")
        try:
            self.store.add_prolongation_line(event_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{ev['contract_id']}/claim-events")
        return redirect(f"/contracts/{ev['contract_id']}/claim-events")

    def decide_claim_event(self, event_id: int, form: Form) -> Response:
        ev = self.store.get_claim_event(event_id)
        if not ev:
            return error_page(["claim event not found"], status=404)
        fields: dict[str, Any] = {
            k: _first(form, k).strip()
            for k in (
                "decision",
                "decision_date",
                "decision_reference",
                "certified_amount",
                "certified_in_claim",
                "certified_override_reason",
                "eot_override_reason",
            )
        }
        granted = _first(form, "eot_days_granted").strip()
        if (
            fields["decision"] not in ("granted", "partly", "rejected")
            or not granted.isdigit()
            or not fields["decision_reference"]
        ):
            return error_page(
                ["decision, granted days and decision reference required"],
                f"/contracts/{ev['contract_id']}/claim-events",
            )
        fields["eot_days_granted"] = int(granted)
        fields["certified_amount"] = fields["certified_amount"] or None
        try:
            self.store.decide_claim_event(event_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{ev['contract_id']}/claim-events")
        return redirect(f"/contracts/{ev['contract_id']}/claim-events")

    def claim_event_status(self, event_id: int, form: Form, status: str) -> Response:
        ev = self.store.get_claim_event(event_id)
        if not ev:
            return error_page(["claim event not found"], status=404)
        try:
            self.store.set_claim_event_status(event_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{ev['contract_id']}/claim-events")
        return redirect(f"/contracts/{ev['contract_id']}/claim-events")

    # -- final account checklist -------------------------------------------
