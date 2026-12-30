"""What every page mixin may assume about the composed App, and the
shared row/form/response types page handlers pass around."""

from __future__ import annotations

from typing import Any

from ..host_stub import host_stub
from ..money import ZERO

# A database row / computed summary: column names to the values SQLite
# and the domain layer put there (str, int, Decimal, None, nested rows).
Row = dict[str, Any]
# A submitted form: field name to its values (parse_qs / multipart give
# lists; _first also accepts a plain string value).
Form = dict[str, Any]
# Uploaded files: field name to (filename, content bytes).
Files = dict[str, tuple[str, bytes]]
# Query string parameters, first value each.
Query = dict[str, str]
# What every page handler returns: status, content type, body, headers.
Response = tuple[int, str, bytes, dict[str, str]]


class PageHost:
    """What every page mixin may assume about the composed App.

    The App class combines all page mixins and owns the store and the
    CSRF token; cross-mixin helpers are declared here so each mixin
    type-checks on its own.  The real implementations live in the
    mixin named for that job and override these declarations.
    """

    store: Any
    csrf_token: str

    _snapshot = host_stub

    def _deduction_resolved(self, other: Row, deduction: Row, latest: dict[str, Any]) -> bool:
        """A consultant deduction is resolved when the item's latest
        cumulative quantity has caught up with what was claimed when
        the deduction was taken (rectified and re-measured)."""
        code = deduction["item_code"]
        claimed_snapshot = self._snapshot(other, "claimed")
        claimed_qty = None
        if claimed_snapshot and code:
            for line in claimed_snapshot["lines"]:
                if line["code"] == code:
                    claimed_qty = line["cum_qty"]
        return bool(code and claimed_qty is not None and latest.get(code, ZERO) >= claimed_qty)

    compute_for_claim = host_stub
    _rate_part_fields = host_stub
    _line_with_prev_parts = host_stub
    _withholdings_block = host_stub
    _withholding_actions = host_stub
    _claim_withholdings = host_stub
    _previous_delay = host_stub
    _manual_amount_errors = host_stub
    _kind_errors = host_stub
    _ensure_defect_deduction_lines = host_stub
    _negative_correction_errors = host_stub
    _sub_compute = host_stub
    _sequence_errors = host_stub
    _project_deductions = host_stub
    _parse_quantities = host_stub
    _parse_claim_scalars = host_stub
    _missing_quantity_codes = host_stub
    _claim_delay_errors = host_stub
    _variation_snapshot = host_stub
    _validate_contract_form = host_stub
    _sub_totals_block = host_stub
    _position_block = host_stub
    _payments_block = host_stub
    _claim_form_fields = host_stub
    _book_claim_notes = host_stub
    _audit_block = host_stub
    _allocation_warnings = host_stub
    _ghost_sub_claim = host_stub
