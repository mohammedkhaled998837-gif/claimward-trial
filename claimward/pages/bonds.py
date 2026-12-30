"""Bonds page: expiry and claim-deadline alerts over all guarantees."""

from __future__ import annotations

import csv
import io
from datetime import date
from typing import Any

from ..importing_table import parse_date
from ..money import fmt
from ..store_bonds import bond_alerts
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_KIND_LABEL = {
    "performance": "ضمان أداء Performance",
    "advance": "ضمان دفعة مقدمة Advance",
    "retention": "ضمان استبدال محتجز Retention",
}


def _alert_params(query: dict[str, str]) -> tuple[date, int]:
    as_of_raw = str(query.get("as_of") or "").strip()
    within_raw = str(query.get("within_days") or "").strip()
    if not as_of_raw or not within_raw:
        raise ValueError(
            "as_of and within_days are required — write the date and the alert horizon in days; no default is assumed"
        )
    as_of = date.fromisoformat(parse_date(as_of_raw, "as_of"))
    if not within_raw.isdigit():
        raise ValueError("within_days must be a whole number of days — refused")
    return as_of, int(within_raw)


class BondsMixin(PageHost):
    def bonds_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        bonds = self.store.list_bonds(contract_id)
        try:
            as_of, within = _alert_params(query)
        except ValueError:
            as_of, within = None, None
        if as_of is not None and within is not None:
            rows, totals = bond_alerts(bonds, as_of, within)
            totals_html = "".join(
                f"<tr><td>{esc(cur)}</td><td class='num'>{fmt(t['standing'])}</td>"
                f"<td class='num'>{fmt(t['expired'])}</td>"
                f"<td class='num'>{fmt(t['due'])}</td></tr>"
                for cur, t in sorted(totals.items())
            )
            summary = f"""
<div class='card'><h2>الإجماليات في {as_of.isoformat()} — Totals as of {as_of.isoformat()},
تنبيه خلال {within} يوم — alert within {within} days</h2>
<table><tr><th>العملة Currency</th><th>قائم Standing</th>
<th>منتهي Expired</th><th>مستحق خلال الأفق Due within horizon</th></tr>
{totals_html}</table></div>"""
        else:
            rows = [dict(b, days_to_expiry=None, days_to_claim=None, alert="") for b in bonds]
            summary = (
                "<p>اكتب تاريخ اليوم وأفق التنبيه بالأيام عشان التنبيهات تتحسب — "
                "مفيش أفق افتراضي. Write the as-of date and the alert horizon "
                "in days; no default horizon is assumed.</p>"
            )
        blocks = "".join(self._bond_block(contract_id, row) for row in rows)
        body = f"""
<h1>الكفالات والضمانات — Bonds and guarantees</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>سجل واحد لكل الضمانات: أداء (GCC 54.1)، دفعة مقدمة (GCC 53.1)،
واستبدال محتجز (GCC 50.2). تاريخ الانتهاء وآخر ميعاد مطالبة زي ما
مكتوبين في صياغة الضمان وانت تنقلهم — البرنامج ما بيخترعش ميعاد.
(One register over performance, advance and retention-substitution
guarantees. Expiry and claim deadline are copied by you from the
bond wording; no deadline is invented.)</p>
<form method='get' action='/contracts/{contract_id}/bonds'>
<div class='grid'>
<div><label>في تاريخ As of *</label><input name='as_of' required></div>
<div><label>تنبيه خلال (يوم) Alert within (days) *</label>
<input name='within_days' required></div>
</div><button>احسب التنبيهات — Show alerts</button></form>
{summary}
{blocks or "<p>لسه مفيش ضمانات مسجلة — no bonds recorded yet.</p>"}"""
        return page("الكفالات والضمانات", body)

    def _bond_block(self, contract_id: int, row: dict[str, Any]) -> str:
        days_expiry = row["days_to_expiry"] if row["days_to_expiry"] is not None else "—"
        days_claim = row["days_to_claim"] if row["days_to_claim"] is not None else "—"
        expiry_input = (
            "<div><label>تاريخ انتهاء الضمان Guarantee expiry</label><input name='expiry_date'></div>"
            if row["kind"] == "retention"
            else ""
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {_KIND_LABEL[row["kind"]]}</h2>
<p>البنك/الضامن Issuer: {esc(row["issuer"])} |
المبلغ Amount: <strong>{fmt(row["amount"])} {esc(row["currency"])}</strong> |
الحالة Status: {esc(row["status"])}<br>
الانتهاء Expiry: {esc(row["expiry_date"] or "not recorded")} ({days_expiry} يوم days) |
آخر ميعاد مطالبة Claim deadline: {esc(row["claim_deadline"] or "not recorded")}
({days_claim} يوم days)<br>
<strong>{esc(row["alert"])}</strong></p>
<form method='post' action='/contracts/{contract_id}/bonds/deadline'>
<input type='hidden' name='kind' value='{row["kind"]}'>
<input type='hidden' name='bond_id' value='{row["id"]}'>
<div class='grid'>
<div><label>آخر ميعاد مطالبة Claim deadline *</label>
<input name='claim_deadline' required></div>
{expiry_input}
<div><label>السبب Reason *</label><input name='reason' required></div>
</div><button>سجل الميعاد — Record deadline</button></form></div>"""

    def bonds_csv(self, contract_id: int, query: dict[str, str]) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        try:
            as_of, within = _alert_params(query)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/bonds")
        rows, _totals = bond_alerts(self.store.list_bonds(contract_id), as_of, within)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "reference",
                "kind",
                "issuer",
                "amount",
                "currency",
                "expiry_date",
                "days_to_expiry",
                "claim_deadline",
                "days_to_claim",
                "status",
                "alert",
            ]
        )
        for row in rows:
            writer.writerow(
                [
                    _safe_csv_cell(row["reference"]),
                    row["kind"],
                    _safe_csv_cell(row["issuer"]),
                    str(row["amount"]),
                    row["currency"],
                    row["expiry_date"],
                    "" if row["days_to_expiry"] is None else row["days_to_expiry"],
                    row["claim_deadline"],
                    "" if row["days_to_claim"] is None else row["days_to_claim"],
                    row["status"],
                    _safe_csv_cell(row["alert"]),
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode(),
            {"Content-Disposition": "attachment; filename=bonds.csv"},
        )

    def set_bond_deadline(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {name: _first(form, name) for name in ("kind", "bond_id", "claim_deadline", "expiry_date", "reason")}
        try:
            self.store.set_bond_deadline(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/bonds")
        self.store.audit(contract_id, "bond_deadline", f"{fields['kind']} {fields['bond_id']}")
        return redirect(f"/contracts/{contract_id}/bonds")
