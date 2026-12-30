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
from .common import PageHost, _first, error_page, esc, redirect


class PaymentsMixin(PageHost):
    def _payments_block(self, contract: dict[str, Any]) -> str:
        cid = contract["id"]
        certified = [c for c in self.store.list_claims(cid) if c["status"] == "certified"]
        alloc_inputs = "".join(
            f"<label>تخصيص لمستخلص {c['number']} — allocate to claim "
            f"{c['number']}</label><input name='alloc_{c['id']}' "
            "inputmode='decimal' placeholder='0'>"
            for c in certified
        )
        rows = ""
        _seen_alloc: dict[int, Decimal] = {}
        for pay in self.store.list_payments(cid):
            alloc_text = ", ".join(f"claim {a['claim_id']}: {fmt(a['amount'])}" for a in pay["allocations"])
            state = f"معكوسة reversed: {esc(pay['reverse_reason'])}" if pay["reversed"] else "سارية active"
            actions = ""
            if not pay["reversed"]:
                correct_inputs = "".join(
                    f"<label>مستخلص {c['number']}</label><input name='alloc_{c['id']}' inputmode='decimal'>"
                    for c in certified
                )
                actions = (
                    f"<form method='post' action='/contracts/{cid}/payments/"
                    f"{pay['id']}/reverse'><label>سبب العكس — reverse "
                    "reason *</label><input name='reason' required>"
                    "<button class='secondary'>عكس الدفعة — Reverse "
                    "payment</button></form>"
                    f"<form method='post' action='/contracts/{cid}/payments/"
                    f"{pay['id']}/correct'>{correct_inputs}"
                    "<label>سبب تصحيح التخصيص — correction reason *</label>"
                    "<input name='reason' required>"
                    "<button class='secondary'>تصحيح التخصيص — Correct "
                    "allocation</button></form>"
                )
            interest_text = "فائدة التأخير مش مسجلة — interest not recorded"
            if contract.get("interest_enabled") == "no":
                interest_text = "مفيش فائدة متفق عليها — no interest agreed"
            elif contract.get("interest_enabled") == "yes" and not pay["reversed"]:
                from datetime import date as _date
                from datetime import timedelta as _td

                _total_interest = ZERO
                _parts = []
                for _a in pay["allocations"]:
                    _cl = self.store.get_claim(_a["claim_id"])
                    if not _cl or not _cl.get("certificate_date") or not contract.get("payment_due_days"):
                        continue
                    _due = _date.fromisoformat(_cl["certificate_date"]) + _td(
                        days=int(Decimal(contract["payment_due_days"]))
                    )
                    _paid = _date.fromisoformat(pay["date_paid"])
                    _days = max(0, (_paid - _due).days)
                    _alloc = Decimal(_a["amount"])
                    # GCC 45.2: an amount increased in a later
                    # certificate earns interest from the date it
                    # would have been certified absent dispute.  For
                    # a corrected version of the same claim that is
                    # the original certificate date, so the increase
                    # part of this allocation runs from the original
                    # due date; allocation up to the original net is
                    # the original amount, oldest due first.
                    _increase_paid = ZERO
                    _increase_days = 0
                    if _cl.get("supersedes_id"):
                        _orig = self.store.get_claim(_cl["supersedes_id"])
                        if _orig and _orig.get("certificate_date"):
                            try:
                                _orig_net = Decimal(
                                    from_jsonable(json.loads(_orig["snapshot_json"]))["summary"]["net_current"]
                                )
                                _new_net = Decimal(
                                    from_jsonable(json.loads(_cl["snapshot_json"]))["summary"]["net_current"]
                                )
                            except (KeyError, TypeError, ValueError):
                                _orig_net = _new_net = ZERO
                            if _new_net > _orig_net:
                                # Cumulative across active payments (and
                                # any paid on the original claim): only
                                # the part of the running total beyond
                                # the original net is increase paid.
                                _prior = _seen_alloc.get(_cl["id"], ZERO) + _seen_alloc.get(_orig["id"], ZERO)
                                _cap = _new_net - _orig_net

                                def _beyond(total: Decimal) -> Decimal:
                                    return min(max(total - _orig_net, ZERO), _cap)

                                _increase_paid = _beyond(_prior + _alloc) - _beyond(_prior)
                                _orig_due = _date.fromisoformat(_orig["certificate_date"]) + _td(
                                    days=int(Decimal(contract["payment_due_days"]))
                                )
                                _increase_days = max(0, (_paid - _orig_due).days)
                    _int = late_interest(
                        _alloc - _increase_paid,
                        Decimal(contract["interest_rate_pct"]),
                        _days,
                        contract["interest_day_count"],
                        Rounding(contract["rounding_rule"]),
                    )
                    _total_interest += _int
                    _parts.append(f"claim {_cl['number']}: {_days} يوم تأخير، فائدة {fmt(_int)}")
                    if _increase_paid > ZERO:
                        _inc_int = late_interest(
                            _increase_paid,
                            Decimal(contract["interest_rate_pct"]),
                            _increase_days,
                            contract["interest_day_count"],
                            Rounding(contract["rounding_rule"]),
                        )
                        _total_interest += _inc_int
                        _parts.append(
                            f"claim {_cl['number']} زيادة GCC 45.2: {fmt(_increase_paid)} "
                            f"x {_increase_days} يوم من استحقاق الشهادة الأصلية، فائدة {fmt(_inc_int)}"
                        )
                interest_text = (
                    "؛ ".join(_parts) + f" — إجمالي الفائدة {fmt(_total_interest)} {esc(contract['currency'])}"
                    if _parts
                    else "تاريخ الشهادة/الاستحقاق مش مسجل — due date not recorded"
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
        return f"""<div class='card'><h2>دفعات المالك — Owner payments</h2>
<p><small>كل دفعة بمرجعها، وتخصيصها على مستخلصات معتمدة لازم يجمع
مبلغها بالظبط؛ مفيش تخصيص تلقائي. الدفعة المكررة بنفس المرجع بتترفض
والإجماليات ما بتتغيرش. Each payment has a reference; allocations to
certified claims must sum exactly to it; no automatic allocation.</small></p>
<table><tr><th>المرجع Reference</th><th>التاريخ Date</th><th>المبلغ Amount</th>
<th>التخصيص Allocation</th><th>فائدة التأخير Late interest</th><th>الحالة State</th></tr>{rows}</table>
<form method='post' action='/contracts/{cid}/payments'><div class='grid'>
<div><label>مرجع الدفعة — Payment reference *</label>
<input name='reference' required></div>
<div><label>تاريخ الدفع — Date paid *</label>
<input name='date_paid' required placeholder='YYYY-MM-DD'></div>
<div><label>المبلغ — Amount *</label>
<input name='amount' required inputmode='decimal'></div></div>
{alloc_inputs}
<button>تسجيل الدفعة — Record payment</button></form>
<form method='post' action='/contracts/{cid}/archive'>
<label>{"سبب إلغاء الأرشفة — unarchive reason" if archived else "سبب الأرشفة — archive reason"} *</label>
<input name='reason' required>
<input type='hidden' name='archived' value='{"0" if archived else "1"}'>
<button class='secondary'>{"إلغاء الأرشفة — Unarchive" if archived else "أرشفة العقد — Archive contract"}</button>
</form></div>"""

    def _allocations_from_form(self, contract_id: int, form: dict[str, Any]) -> list[tuple[int, Decimal]]:
        claims = self.store.list_claims(contract_id)
        known_ids = {str(claim["id"]) for claim in claims}
        # An allocation field for a claim that does not exist on this
        # contract (alloc_999394), or under a noncanonical spelling
        # of a real one (alloc_01, alloc_١), is refused by name,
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
            assert digits is not None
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
                    f"خانة التوزيع {field}={entered} بتسمي مستخلص بتاع عقد تاني؛ مفيش حاجة اتحفظت — "
                    f"allocation field {field}={entered} names "
                    f"claim {other['number']} (id {other['id']}), "
                    f"which belongs to another contract (contract "
                    f"{other['contract_id']}), not contract "
                    f"{contract_id}; nothing was saved"
                )
            raise ValueError(
                f"خانة التوزيع {field}={entered} بتسمي مستخلص مش موجود على العقد ده؛ مفيش حاجة اتحفظت — "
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
                [
                    f"الدفعة {payment_id} مش موجودة على العقد {contract_id}؛ مفيش حاجة اتغيرت — "
                    f"payment {payment_id} not found on contract {contract_id} — not found, nothing changed"
                ],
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
                    f"تحذير: المعتمد لمقاولين الباطن على بند {code} هو "
                    f"{qty} أكبر من المعتمد الرئيسي الحالي {main_cum} "
                    f"(زيادة {qty - main_cum}) — الرئيسي اتخفّض بعد "
                    "اعتماد الباطن، راجع قبل دفع جديد. Allocation "
                    "exceeds current main certified cumulative."
                )
        return "".join(f"<div class='err'>{esc(w)}</div>" for w in warnings)
