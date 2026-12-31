"""Cash flow forecast register (SPD GCC 43.1).

When the Program is updated the Contractor provides an updated cash
flow forecast.  Each version is recorded by the engineer: reference,
forecast date, the currency named explicitly, and month lines.  A
version can be cancelled and restored with a written reason; the
standing version with the latest forecast date is current and older
standing versions are superseded, never deleted.  Actuals are the
certified contributions grouped by month (an original claim in its
period-end month, a correction's difference in its certificate
month, so a closed month never changes), and
actual receipts are standing payments grouped by the month they were
paid, with a reversal negative in its own month, compared with the same
forecast month by month with monthly and cumulative variance.  A
forecast in a currency other than the contract currency is converted
on the forecasts page at the standing Contract exchange rate recorded
for the pair (GCC 43.1); with no standing rate recorded it is shown
unconverted and named, and no rate is invented.
"""

from __future__ import annotations

import json
import re
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .domain import from_jsonable
from .importing_table import parse_date
from .money import ZERO, parse_decimal
from .store_archive_guard import archived_guard
from .store_identity import identity_key, name_too_long
from .store_register import set_entry_status

if TYPE_CHECKING:
    from .store import Store

_MONTH = re.compile(r"^(\d{4})-(\d{2})$")


def _parse_lines(raw: str) -> list[tuple[str, Decimal]]:
    lines: list[tuple[str, Decimal]] = []
    seen: set[str] = set()
    for number, text in enumerate(raw.splitlines(), start=1):
        text = text.strip()
        if not text:
            continue
        month, sep, amount_text = text.partition("=")
        month = month.strip()
        amount_text = amount_text.strip()
        if not sep or not month or not amount_text:
            raise ValueError(f"lines line {number}: {text!r} is not 'YYYY-MM = amount' — refused, nothing stored")
        match = _MONTH.match(month)
        if not match or not 1 <= int(match.group(2)) <= 12:
            raise ValueError(
                f"lines line {number}: month {month} is not a real YYYY-MM month — refused, nothing stored"
            )
        if month in seen:
            raise ValueError(
                f"lines line {number}: month {month} appears twice in one forecast — refused, nothing stored"
            )
        seen.add(month)
        amount = parse_decimal(amount_text, f"lines line {number} amount")
        if amount < 0:
            raise ValueError(f"lines line {number}: amount {amount} for {month} is negative — refused, nothing stored")
        lines.append((month, amount))
    if not lines:
        raise ValueError("lines is required: at least one 'YYYY-MM = amount' line — refused, nothing stored")
    return sorted(lines)


def _validated(fields: dict[str, Any]) -> tuple[str, str, str, list[tuple[str, Decimal]]]:
    reference = str(fields.get("reference") or "").strip()
    if not reference:
        raise ValueError("reference is required — refused, nothing stored")
    too_long = name_too_long("reference", reference)
    if too_long:
        raise ValueError(too_long)
    raw_date = str(fields.get("forecast_date") or "").strip()
    if not raw_date:
        raise ValueError("forecast_date is required — refused, nothing stored")
    forecast_date = parse_date(raw_date, "forecast_date")
    currency = str(fields.get("currency") or "").strip()
    if not currency:
        raise ValueError("currency is required: name the forecast currency explicitly — refused, nothing stored")
    too_long = name_too_long("currency", currency)
    if too_long:
        raise ValueError(too_long)
    lines = _parse_lines(str(fields.get("lines") or ""))
    return reference, forecast_date, currency, lines


def _with_lines(self: Store, row: dict[str, Any]) -> dict[str, Any]:
    row["lines"] = [
        dict(r)
        for r in self.conn.execute(
            "SELECT month, amount FROM cash_flow_forecast_lines WHERE forecast_id=? ORDER BY month",
            (row["id"],),
        )
    ]
    return row


def _list_cash_flow_forecasts(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        _with_lines(self, dict(r))
        for r in self.conn.execute(
            "SELECT * FROM cash_flow_forecasts WHERE contract_id=? ORDER BY forecast_date, id",
            (contract_id,),
        )
    ]


def _get_cash_flow_forecast(self: Store, forecast_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM cash_flow_forecasts WHERE id=?", (forecast_id,)).fetchone()
    return _with_lines(self, dict(row)) if row else None


def _current_cash_flow_forecast(self: Store, contract_id: int) -> dict[str, Any] | None:
    standing = [r for r in _list_cash_flow_forecasts(self, contract_id) if r["status"] == "standing"]
    return standing[-1] if standing else None


@archived_guard("contract", "create_cash_flow_forecast")
def _create_cash_flow_forecast(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference, forecast_date, currency, lines = _validated(fields)
        for row in _list_cash_flow_forecasts(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"cash flow forecast {reference} is the same forecast "
                    f"as recorded {row['reference']} (case/space/invisible "
                    "variants are one forecast) — same reference twice "
                    "refused, nothing stored"
                )
        cur = self.conn.execute(
            "INSERT INTO cash_flow_forecasts"
            " (contract_id, reference, forecast_date, currency, history)"
            " VALUES (?,?,?,?,?)",
            (
                contract_id,
                reference,
                forecast_date,
                currency,
                f"recorded {reference} {currency} on {forecast_date}",
            ),
        )
        forecast_id = cur.lastrowid
        self.conn.executemany(
            "INSERT INTO cash_flow_forecast_lines (forecast_id, month, amount) VALUES (?,?,?)",
            [(forecast_id, month, str(amount)) for month, amount in lines],
        )
        self.conn.commit()
        return forecast_id


@archived_guard("forecast", "set_cash_flow_forecast_status")
def _set_cash_flow_forecast_status(self: Store, forecast_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "cash_flow_forecasts",
            _get_cash_flow_forecast(self, forecast_id),
            status,
            reason,
            "cash flow forecast",
            subject="cash flow forecast",
        )


def _version_amounts(row: Any) -> tuple[dict[str, Decimal], dict[str, Any]]:
    certified = from_jsonable(json.loads(row["certified_snapshot_json"]))
    summary = certified.get("summary", {})
    claimed_gross = Decimal(summary.get("gross_current", ZERO))
    if row["snapshot_json"]:
        claimed = from_jsonable(json.loads(row["snapshot_json"])).get("summary", {})
        claimed_gross = Decimal(claimed.get("gross_current", claimed_gross))
    certified_gross = Decimal(summary.get("gross_current", ZERO))
    amounts = {
        "claimed": claimed_gross,
        "certified": certified_gross,
        "deducted": (
            (claimed_gross - certified_gross)
            + Decimal(summary.get("other_deductions") or ZERO)
            + Decimal(summary.get("withholding_withheld") or ZERO)
            - Decimal(summary.get("withholding_released") or ZERO)
        ),
        "net": Decimal(summary.get("net_current", ZERO)),
    }
    return amounts, summary


def _certified_contributions(self: Store, contract_id: int) -> list[dict[str, Any]]:
    """One certified contribution per certified claim version.

    The original claim stays in its period-end month at its
    certified figure, so a closed month never changes. A corrected
    version contributes only its difference from the last certified
    version in its chain, dated by its certificate: March 1500
    corrected to 800 in April reads March 1500, April -700,
    cumulative 800, and April opens where March closed. The
    quarterly/annual report and certified net by month both read
    these contributions, so a closed quarter never changes either.

    Only a version that was actually certified counts: a corrected
    version submitted, never certified, and cancelled by a later
    version (returned, then reworked) has no certified snapshot and
    never enters; the later certified version contributes its
    difference from the last certified version in its chain, walking
    through the uncertified one, so March 1500, the uncertified 800
    nowhere, May -700.
    """
    rows = list(
        self.conn.execute(
            "SELECT id, number, version, status, period_from, period_to, certificate_date, "
            "supersedes_id, rework_of_id, snapshot_json, certified_snapshot_json "
            "FROM claims WHERE contract_id=? ORDER BY id",
            (contract_id,),
        )
    )
    parents: dict[int, int | None] = {}
    versions: dict[int, tuple[dict[str, Decimal], dict[str, Any]]] = {}
    for row in rows:
        parents[row["id"]] = row["supersedes_id"] or row["rework_of_id"]
        if row["status"] in ("certified", "superseded") and row["certified_snapshot_json"]:
            versions[row["id"]] = _version_amounts(row)
    contributions: list[dict[str, Any]] = []
    for row in rows:
        if row["id"] not in versions:
            continue
        amounts, summary = versions[row["id"]]
        ancestor = parents[row["id"]]
        seen: set[int] = set()
        while ancestor is not None and ancestor not in versions and ancestor not in seen:
            seen.add(ancestor)
            ancestor = parents.get(ancestor)
        if ancestor is not None and ancestor in versions:
            previous = versions[ancestor][0]
            amounts = {key: amounts[key] - previous[key] for key in amounts}
            contribution_date = str(row["certificate_date"] or row["period_to"])
            correction = True
        else:
            contribution_date = str(row["period_to"])
            correction = False
        contributions.append(
            {
                "claim_id": row["id"],
                "number": row["number"],
                "version": row["version"],
                "period_from": row["period_from"],
                "period_to": row["period_to"],
                "certificate_date": row["certificate_date"],
                "date": contribution_date,
                "month": contribution_date[:7],
                "correction": correction,
                **amounts,
                "summary": summary,
            }
        )
    return contributions


def _certified_net_by_month(self: Store, contract_id: int) -> dict[str, Decimal]:
    """Certified net by month; a correction lands in its own month."""
    totals: dict[str, Decimal] = {}
    for contribution in _certified_contributions(self, contract_id):
        month = contribution["month"]
        totals[month] = totals.get(month, ZERO) + contribution["net"]
    return totals


def _receipts_by_month(self: Store, contract_id: int) -> dict[str, Decimal]:
    """Cash received by month; a reversal is negative in its month.

    The payment stays in the month it was paid and the reversal
    lands in the month it happened, so a closed month never
    changes. A reversal recorded before reversed_on existed has
    no known month, so it nets in the paid month as before --
    no month is invented for it.
    """
    totals: dict[str, Decimal] = {}
    for row in self.conn.execute(
        "SELECT date_paid, amount, reversed, reversed_on FROM payments WHERE contract_id=? ORDER BY date_paid, id",
        (contract_id,),
    ):
        amount = Decimal(row["amount"])
        month = str(row["date_paid"])[:7]
        totals[month] = totals.get(month, ZERO) + amount
        if row["reversed"]:
            reversal_month = str(row["reversed_on"] or row["date_paid"])[:7]
            totals[reversal_month] = totals.get(reversal_month, ZERO) - amount
    return totals


def _converted_current_forecast(
    self: Store, contract_id: int
) -> tuple[dict[str, Any] | None, dict[str, Decimal] | None, dict[str, Any] | None]:
    """Current forecast lines in the contract currency.

    Returns (current, forecast_by_month, conversion).  forecast is
    None when the current forecast is in another currency and no
    standing Contract exchange rate is recorded for the pair; no
    rate is invented.  conversion is the rate record used, if any.
    """
    contract = self.get_contract(contract_id)
    current = _current_cash_flow_forecast(self, contract_id)
    if contract is None or current is None:
        return current, None, None
    if " ".join(str(current["currency"]).split()).casefold() == " ".join(str(contract["currency"]).split()).casefold():
        return current, {line["month"]: Decimal(line["amount"]) for line in current["lines"]}, None
    forecast: dict[str, Decimal] = {}
    conversion: dict[str, Any] | None = None
    try:
        for line in current["lines"]:
            conversion = self.convert_contract_exchange(
                contract_id, current["currency"], contract["currency"], Decimal(line["amount"])
            )
            forecast[line["month"]] = Decimal(conversion["converted"])
    except ValueError:
        return current, None, None
    return current, forecast, conversion


def _cash_receipts_comparison(self: Store, contract_id: int) -> dict[str, Any]:
    """Forecast vs actual receipts by month, with variance.

    Variance is receipts minus forecast.  A month with a forecast
    line and no receipts recorded shows receipts 0 and its full
    negative variance; a month with receipts and no forecast line
    is named by forecast None and carries no monthly variance.
    Cumulative columns sum the known forecast lines and receipts.
    """
    current, forecast, conversion = _converted_current_forecast(self, contract_id)
    receipts = _receipts_by_month(self, contract_id)
    rows: list[dict[str, Any]] = []
    if forecast is not None:
        cumulative_forecast = ZERO
        cumulative_receipts = ZERO
        for month in sorted(set(forecast) | set(receipts)):
            forecast_amount = forecast.get(month)
            receipts_amount = receipts.get(month, ZERO)
            cumulative_forecast += forecast_amount or ZERO
            cumulative_receipts += receipts_amount
            rows.append(
                {
                    "month": month,
                    "forecast": forecast_amount,
                    "receipts": receipts_amount,
                    "variance": None if forecast_amount is None else receipts_amount - forecast_amount,
                    "cumulative_forecast": cumulative_forecast,
                    "cumulative_receipts": cumulative_receipts,
                    "cumulative_variance": cumulative_receipts - cumulative_forecast,
                }
            )
    return {
        "current": current,
        "forecast": forecast,
        "conversion": conversion,
        "receipts": receipts,
        "rows": rows,
        "forecast_total": sum(forecast.values(), ZERO) if forecast is not None else None,
        "receipts_total": sum(receipts.values(), ZERO),
    }
