"""Recording, reversing, and correcting contract payments."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from ..domain import (
    from_jsonable,
    late_interest,
)
from ..field_names import noncanonical_numbered_field_error, numbered_field
from ..money import (
    ZERO,
    Rounding,
    fmt,
    parse_decimal,
)
from ..store_identity import present
from .common import PageHost, _first, error_page, esc, redirect


class PaymentsMixin(PageHost):
    def _payments_block(self, contract: dict[str, Any]) -> str:
        cid = contract["id"]
        certified = [c for c in self.store.list_claims(cid) if c["status"] == "certified"]
        alloc_inputs = "".join(
            f"<label>allocate to claim {c['number']}</label><input name='alloc_{c['id']}' "
            "inputmode='decimal' placeholder='0'>"
            for c in certified
        )
        rows = ""
        _seen_alloc: dict[int, Decimal] = {}
        for pay in self.store.list_payments(cid):
            alloc_text = ", ".join(f"claim {a['claim_id']}: {fmt(a['amount'])}" for a in pay["allocations"])
            state = f"reversed: {esc(pay['reverse_reason'])}" if pay["reversed"] else "active"
            actions = ""
            if not pay["reversed"]:
                correct_inputs = "".join(
                    f"<label>claim {c['number']}</label><input name='alloc_{c['id']}' inputmode='decimal'>"
                    for c in certified
                )
                actions = (
                    f"<form method='post' action='/contracts/{cid}/payments/"
                    f"{pay['id']}/reverse'><label>reverse "
                    "reason *</label><input name='reason' required>"
                    "<button class='secondary'>Reverse "
                    "payment</button></form>"
                    f"<form method='post' action='/contracts/{cid}/payments/"
                    f"{pay['id']}/correct'>{correct_inputs}"
                    "<label>correction reason *</label>"
                    "<input name='reason' required>"
                    "<button class='secondary'>Correct "
                    "allocation</button></form>"
                )
            interest_text = "interest not recorded"
            if contract.get("interest_enabled") == "no":
                interest_text = "no interest agreed"
            elif contract.get("interest_enabled") == "yes" and not pay["reversed"]:
                from datetime import date as _date
                from datetime import timedelta as _td

                _total_interest = ZERO
                _parts = []
                for _a in pay["allocations"]:
                    _cl = self.store.get_claim(_a["claim_id"])
                    if not _cl or not _cl.get("certificate_date") or not contract.get("payment_due_days"):
                        continue
                    _paid = _date.fromisoformat(pay["date_paid"])
                    _alloc = Decimal(_a["amount"])
                    # Debt is layers: the part that stayed the whole
                    # time keeps the oldest date in the whole
                    # correction chain, however many corrections. A
                    # decrease is taken off the newest layer, an
                    # increase is a new layer from its own day, and
                    # a payment pays the oldest layer first.
                    _chain = []
                    _seen_ids = set()
                    _cur = _cl
                    while _cur and _cur["id"] not in _seen_ids:
                        _seen_ids.add(_cur["id"])
                        _chain.append(_cur)
                        _cur = self.store.get_claim(_cur["supersedes_id"]) if _cur.get("supersedes_id") else None
                    _chain.reverse()
                    _layers: list[list[Any]] = []
                    _prev_net = ZERO
                    _cut_seen = False
                    for _ver in _chain:
                        if not _ver.get("certificate_date"):
                            continue
                        try:
                            _net = Decimal(from_jsonable(json.loads(_ver["snapshot_json"]))["summary"]["net_current"])
                        except (KeyError, TypeError, ValueError):
                            _net = _prev_net
                        _due = _date.fromisoformat(_ver["certificate_date"]) + _td(
                            days=int(Decimal(contract["payment_due_days"]))
                        )
                        _delta = _net - _prev_net
                        if _delta > ZERO:
                            # An increase with no earlier decrease is
                            # the GCC 45.2 increase: it runs from the
                            # original due date. Once a decrease has
                            # cut the newest layer, a later increase
                            # is a new layer from its own day.
                            _layer_due = _layers[0][1] if _layers and not _cut_seen else _due
                            _layers.append([_delta, _layer_due, bool(_layers) and not _cut_seen])
                        elif _delta < ZERO:
                            _cut_seen = True
                            _cut = -_delta
                            while _cut > ZERO and _layers:
                                _take = min(_layers[-1][0], _cut)
                                _layers[-1][0] -= _take
                                _cut -= _take
                                if _layers[-1][0] == ZERO:
                                    _layers.pop()
                        _prev_net = _net
                    if not _layers:
                        _due = _date.fromisoformat(_cl["certificate_date"]) + _td(
                            days=int(Decimal(contract["payment_due_days"]))
                        )
                        _layers = [[_alloc, _due, False]]
                    # Earlier active payments on any version of this
                    # claim already paid the oldest layers first.
                    _prior = sum((_seen_alloc.get(_v["id"], ZERO) for _v in _chain), ZERO)
                    _remaining = _alloc
                    for _layer_amount, _layer_due, _gcc in _layers:
                        if _remaining <= ZERO:
                            break
                        _already = min(_layer_amount, _prior)
                        _prior -= _already
                        _paying = min(_layer_amount - _already, _remaining)
                        if _paying <= ZERO:
                            continue
                        _remaining -= _paying
                        _days = max(0, (_paid - _layer_due).days)
                        _int = late_interest(
                            _paying,
                            Decimal(contract["interest_rate_pct"]),
                            _days,
                            contract["interest_day_count"],
                            Rounding(contract["rounding_rule"]),
                        )
                        _total_interest += _int
                        _parts.append(
                            f"claim {_cl['number']} layer {fmt(_paying)} due {_layer_due.isoformat()}"
                            f"{' (GCC 45.2)' if _gcc else ''}: "
                            f"{_days} days late, interest {fmt(_int)}"
                        )
                    if _remaining > ZERO:
                        _days = max(0, (_paid - _layers[-1][1]).days)
                        _int = late_interest(
                            _remaining,
                            Decimal(contract["interest_rate_pct"]),
                            _days,
                            contract["interest_day_count"],
                            Rounding(contract["rounding_rule"]),
                        )
                        _total_interest += _int
                        _parts.append(f"claim {_cl['number']}: {_days} days late, interest {fmt(_int)}")
                interest_text = (
                    "; ".join(_parts) + f" — total interest {fmt(_total_interest)} {esc(contract['currency'])}"
                    if _parts
                    else "certificate/due date not recorded"
                )
            if not pay["reversed"]:
                for _a in pay["allocations"]:
                    _seen_alloc[_a["claim_id"]] = _seen_alloc.get(_a["claim_id"], ZERO) + Decimal(_a["amount"])
            rows += (
                f"<tr><td>{esc(pay['reference'])}</td>"
                f"<td>{esc(pay['date_paid'])}</td>"
                f"<td class='num'>{fmt(pay['amount'])}</td>"
                f"<td>{esc(alloc_text)}</td><td>{esc(interest_text)}</td>"
                f"<td>{state}{actions}</td></tr>"
            )
        archived = contract.get("archived")
        return f"""<div class='card'><h2>Owner payments</h2>
<p><small>Each payment has its reference; its allocation to
certified claims must sum exactly to its amount; there is no
automatic allocation. A duplicate payment with the same reference
is refused and the totals do not change.</small></p>
<table><tr><th>Reference</th><th>Date</th><th>Amount</th>
<th>Allocation</th><th>Late interest</th><th>State</th></tr>{rows}</table>
<form method='post' action='/contracts/{cid}/payments'><div class='grid'>
<div><label>Payment reference *</label>
<input name='reference' required></div>
<div><label>Date paid *</label>
<input name='date_paid' required placeholder='YYYY-MM-DD'></div>
<div><label>Amount *</label>
<input name='amount' required inputmode='decimal'></div></div>
{alloc_inputs}
<button>Record payment</button></form>
<form method='post' action='/contracts/{cid}/archive'>
<label>{"unarchive reason" if archived else "archive reason"} *</label>
<input name='reason' required>
<input type='hidden' name='archived' value='{"0" if archived else "1"}'>
<button class='secondary'>{"Unarchive" if archived else "Archive contract"}</button>
</form></div>"""

    def _allocations_from_form(self, contract_id: int, form: dict[str, Any]) -> list[tuple[int, Decimal]]:
        claims = self.store.list_claims(contract_id)
        known_ids = {str(claim["id"]) for claim in claims}
        # An allocation field for a claim that does not exist on this
        # contract (alloc_999394), or under a noncanonical spelling
        # of a real one (alloc_01, or an Arabic-Indic digit), is
        # refused by name,
        # never folded into a bare sum mismatch.  A blank such field
        # entered nothing, so it stays harmless.
        for field in sorted(form):
            parsed = numbered_field(field, ("alloc",))
            if parsed is None:
                continue
            entered = _first(form, field).strip()
            spelling_error = noncanonical_numbered_field_error(
                field, entered, ("alloc",), "allocation", nothing_saved="nothing was saved"
            )
            if spelling_error:
                raise ValueError(spelling_error)
            digits = parsed[1]
            if not entered or digits in known_ids:
                continue
            # A non-digit suffix with a typed value was refused above.
            digits = present(digits, "allocation field number")
            # An id beyond SQLite's int64 range cannot name a claim;
            # comparing as text keeps it out of the database lookup,
            # which would raise OverflowError and drop the request
            # instead of refusing by name like any ghost allocation.
            beyond_int64 = len(digits) > 19 or (len(digits) == 19 and digits > "9223372036854775807")
            # Name the other contract when the claim is real but
            # not this contract's.
            other = None if beyond_int64 else self.store.get_claim(int(digits))
            if other:
                raise ValueError(
                    f"allocation field {field}={entered} names "
                    f"claim {other['number']} (id {other['id']}), "
                    f"which belongs to another contract (contract "
                    f"{other['contract_id']}), not contract "
                    f"{contract_id}; nothing was saved"
                )
            raise ValueError(
                f"allocation field {field}={entered} names claim "
                f"{digits}, which does not exist on this "
                f"contract; nothing was saved"
            )
        out: list[tuple[int, Decimal]] = []
        for claim in claims:
            raw = _first(form, f"alloc_{claim['id']}").strip()
            if raw:
                out.append((claim["id"], parse_decimal(raw, "allocation")))
        return out

    def record_payment(self, contract_id: int, form: dict[str, Any]) -> tuple[int, str, bytes, dict[str, str]]:
        try:
            self.store.record_payment(
                contract_id,
                _first(form, "reference"),
                _first(form, "date_paid"),
                parse_decimal(_first(form, "amount"), "amount"),
                self._allocations_from_form(contract_id, form),
            )
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}")
        return redirect(f"/contracts/{contract_id}")

    def _payment_not_in_contract(
        self, contract_id: int, payment_id: int
    ) -> tuple[int, str, bytes, dict[str, str]] | None:
        """404 when the URL contract does not own the payment (review
        117: reverse via /contracts/999/... used to succeed)."""
        if not self.store.get_contract(contract_id) or not any(
            pay["id"] == payment_id for pay in self.store.list_payments(contract_id)
        ):
            return error_page(
                [f"payment {payment_id} not found on contract {contract_id} — not found, nothing changed"],
                f"/contracts/{contract_id}",
                status=404,
            )
        return None

    def reverse_payment(
        self, contract_id: int, payment_id: int, form: dict[str, Any]
    ) -> tuple[int, str, bytes, dict[str, str]]:
        missing = self._payment_not_in_contract(contract_id, payment_id)
        if missing:
            return missing
        try:
            self.store.reverse_payment(payment_id, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}")
        return redirect(f"/contracts/{contract_id}")

    def correct_payment(
        self, contract_id: int, payment_id: int, form: dict[str, Any]
    ) -> tuple[int, str, bytes, dict[str, str]]:
        missing = self._payment_not_in_contract(contract_id, payment_id)
        if missing:
            return missing
        try:
            self.store.correct_allocation(
                payment_id, self._allocations_from_form(contract_id, form), _first(form, "reason")
            )
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}")
        return redirect(f"/contracts/{contract_id}")

    def archive_contract(self, contract_id: int, form: dict[str, Any]) -> tuple[int, str, bytes, dict[str, str]]:
        try:
            self.store.set_archived(contract_id, _first(form, "archived") == "1", _first(form, "reason"))
        except ValueError as exc:
            status = 404 if "not found" in str(exc) else 400
            return error_page([str(exc)], f"/contracts/{contract_id}", status=status)
        return redirect(f"/contracts/{contract_id}")

    def _allocation_warnings(self, contract_id: int) -> str:
        _, per_item = self.store.previous_position(contract_id)
        allocated: dict[str, Decimal] = {}
        for sub in self.store.list_subcontracts(contract_id):
            for claim in self.store.list_sub_claims(sub["id"]):
                if claim["status"] != "certified":
                    continue
                snap = from_jsonable(json.loads(claim["snapshot_json"]))
                for line in snap["lines"]:
                    allocated[line["main_item_code"]] = allocated.get(line["main_item_code"], ZERO) + Decimal(
                        line["certified_qty"]
                    )
        warnings = []
        for code, qty in sorted(allocated.items()):
            main_cum = per_item.get(code, {}).get("cum_qty", ZERO)
            if qty > main_cum:
                warnings.append(
                    f"Warning: the subcontractor certified quantity on item {code} is "
                    f"{qty}, greater than the current main certified cumulative {main_cum} "
                    f"(excess {qty - main_cum}) — the main certified quantity was reduced "
                    "after the subcontractor certification; review before a new payment. "
                    "Allocation exceeds current main certified cumulative."
                )
        return "".join(f"<div class='err'>{esc(w)}</div>" for w in warnings)
