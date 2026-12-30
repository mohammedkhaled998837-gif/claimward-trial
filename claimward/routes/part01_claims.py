"""Route table part 1 of 10, in the original dispatch order.

Sections: healthz, ?, contracts, import-boq, variations, claims, check-measurements, import-variation, reverse-boq, items, settings, backup, restore, subcontractors, subclaims.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

Route = tuple[str, str, Callable[[re.Match[str]], tuple[int, str, bytes, dict[str, str]]]]


def routes(app: Any, form: dict[str, Any], files: dict[str, tuple[str, bytes]], query: dict[str, str]) -> list[Route]:
    return [
        ("GET", r"^/healthz$", lambda m: app._health()),
        ("GET", r"^/metrics$", lambda m: app._metrics()),
        ("GET", r"^/$", lambda m: app.home()),
        ("POST", r"^/contracts$", lambda m: app.create_contract(form)),
        ("GET", r"^/contracts/(\d+)$", lambda m: app.contract_page(int(m.group(1)), query)),
        ("POST", r"^/contracts/(\d+)/import-boq$", lambda m: app.import_boq(int(m.group(1)), files, form)),
        ("POST", r"^/contracts/(\d+)/import-boq/confirm$", lambda m: app.confirm_boq(int(m.group(1)), form)),
        ("POST", r"^/contracts/(\d+)/variations$", lambda m: app.create_variation(int(m.group(1)), form)),
        ("POST", r"^/variations/(\d+)/approve$", lambda m: app.approve_variation(int(m.group(1)), form)),
        ("GET", r"^/contracts/(\d+)/claims/new$", lambda m: app.new_claim_page(int(m.group(1)))),
        ("POST", r"^/contracts/(\d+)/claims$", lambda m: app.create_claim(int(m.group(1)), form)),
        (
            "POST",
            r"^/contracts/(\d+)/check-measurements$",
            lambda m: app.check_measurements(int(m.group(1)), files, form),
        ),
        ("GET", r"^/claims/(\d+)$", lambda m: app.claim_page(int(m.group(1)), query)),
        ("GET", r"^/claims/(\d+)/print$", lambda m: app.claim_page(int(m.group(1)), query, printable=True)),
        ("GET", r"^/claims/(\d+)/export\.csv$", lambda m: app.claim_csv(int(m.group(1)))),
        (
            "GET",
            r"^/claims/(\d+)/claimed$",
            lambda m: app.claim_page(int(m.group(1)), query, printable=True, view="claimed"),
        ),
        (
            "GET",
            r"^/claims/(\d+)/certified$",
            lambda m: app.claim_page(int(m.group(1)), query, printable=True, view="certified"),
        ),
        ("GET", r"^/claims/(\d+)/claimed\.csv$", lambda m: app.claim_csv(int(m.group(1)), view="claimed")),
        ("GET", r"^/claims/(\d+)/certified\.csv$", lambda m: app.claim_csv(int(m.group(1)), view="certified")),
        ("POST", r"^/claims/(\d+)/quantities$", lambda m: app.update_quantities(int(m.group(1)), form)),
        (
            "POST",
            r"^/claims/(\d+)/import-measurements$",
            lambda m: app.import_measurements(int(m.group(1)), files, form),
        ),
        (
            "POST",
            r"^/claims/(\d+)/measurement-sheets$",
            lambda m: app.add_measurement_sheet(int(m.group(1)), form),
        ),
        ("POST", r"^/claims/(\d+)/submit$", lambda m: app.submit_claim(int(m.group(1)), form)),
        ("POST", r"^/claims/(\d+)/deductions$", lambda m: app.add_deductions(int(m.group(1)), form, files)),
        ("POST", r"^/claims/(\d+)/withholdings$", lambda m: app.add_withholding(int(m.group(1)), form)),
        (
            "POST",
            r"^/claims/(\d+)/withholdings/(\d+)/withdraw$",
            lambda m: app.withdraw_withholding(int(m.group(1)), int(m.group(2))),
        ),
        (
            "POST",
            r"^/claims/(\d+)/withholdings/(\d+)/release$",
            lambda m: app.release_withholding(int(m.group(1)), int(m.group(2)), form),
        ),
        (
            "POST",
            r"^/claims/(\d+)/withholdings/(\d+)/undo-release$",
            lambda m: app.undo_release_withholding(int(m.group(1)), int(m.group(2))),
        ),
        ("POST", r"^/claims/(\d+)/certify$", lambda m: app.certify_claim(int(m.group(1)), form)),
        (
            "POST",
            r"^/contracts/(\d+)/import-variation$",
            lambda m: app.import_variation(int(m.group(1)), files, form),
        ),
        ("POST", r"^/contracts/(\d+)/reverse-boq$", lambda m: app.reverse_boq(int(m.group(1)))),
        (
            "POST",
            r"^/contracts/(\d+)/items/(\d+)/delete$",
            lambda m: app.delete_item(int(m.group(1)), int(m.group(2))),
        ),
        ("GET", r"^/contracts/(\d+)/settings$", lambda m: app.settings_page(int(m.group(1)))),
        ("POST", r"^/contracts/(\d+)/settings$", lambda m: app.update_settings(int(m.group(1)), form)),
        ("POST", r"^/variations/(\d+)/withdraw$", lambda m: app.withdraw_variation(int(m.group(1)), form)),
        ("POST", r"^/variations/(\d+)/amend$", lambda m: app.amend_variation(int(m.group(1)), form)),
        (
            "POST",
            r"^/claims/(\d+)/deductions/(\d+)/delete$",
            lambda m: app.delete_deduction(int(m.group(1)), int(m.group(2))),
        ),
        (
            "POST",
            r"^/claims/(\d+)/measurement-sheets/(\d+)/delete$",
            lambda m: app.delete_measurement_sheet(int(m.group(1)), int(m.group(2))),
        ),
        ("POST", r"^/claims/(\d+)/cancel$", lambda m: app.cancel_claim(int(m.group(1)))),
        ("POST", r"^/claims/(\d+)/supersede$", lambda m: app.supersede_claim(int(m.group(1)))),
        ("POST", r"^/claims/(\d+)/unsubmit$", lambda m: app.unsubmit_claim(int(m.group(1)))),
        ("POST", r"^/claims/(\d+)/return$", lambda m: app.return_claim(int(m.group(1)), form)),
        ("POST", r"^/claims/(\d+)/undo-return$", lambda m: app.undo_return_claim(int(m.group(1)))),
        ("POST", r"^/claims/(\d+)/rework$", lambda m: app.rework_claim(int(m.group(1)))),
        ("GET", r"^/backup$", lambda m: app.backup_download()),
        ("POST", r"^/restore$", lambda m: app.restore_backup(form, files)),
        ("GET", r"^/contracts/(\d+)/subcontractors$", lambda m: app.subcontractors_page(int(m.group(1)), query)),
        ("POST", r"^/contracts/(\d+)/subcontractors$", lambda m: app.create_subcontractor(int(m.group(1)), form)),
        ("GET", r"^/subcontractors/(\d+)$", lambda m: app.subcontractor_page(int(m.group(1)), query)),
        ("POST", r"^/subcontractors/(\d+)/delete$", lambda m: app.delete_subcontractor(int(m.group(1)))),
        (
            "POST",
            r"^/subcontractors/(\d+)/items/(\d+)/delete$",
            lambda m: app.delete_sub_item(int(m.group(1)), int(m.group(2))),
        ),
        ("POST", r"^/subcontractors/(\d+)/items$", lambda m: app.add_sub_item(int(m.group(1)), form)),
        ("POST", r"^/subcontractors/(\d+)/claims$", lambda m: app.create_sub_claim(int(m.group(1)), form)),
        ("GET", r"^/subclaims/(\d+)$", lambda m: app.sub_claim_page(int(m.group(1)))),
        ("GET", r"^/subclaims/(\d+)/statement\.csv$", lambda m: app.sub_statement_csv(int(m.group(1)))),
        ("POST", r"^/subclaims/(\d+)/quantities$", lambda m: app.sub_quantities(int(m.group(1)), form)),
        ("POST", r"^/subclaims/(\d+)/deductions$", lambda m: app.sub_deduction(int(m.group(1)), form)),
        (
            "POST",
            r"^/subclaims/(\d+)/deductions/(\d+)/delete$",
            lambda m: app.sub_deduction_delete(int(m.group(1)), int(m.group(2)), form),
        ),
        ("POST", r"^/subclaims/(\d+)/submit$", lambda m: app.sub_submit(int(m.group(1)), form)),
        ("POST", r"^/subclaims/(\d+)/certify$", lambda m: app.sub_certify(int(m.group(1)), form)),
        ("POST", r"^/subclaims/(\d+)/withdraw$", lambda m: app.sub_withdraw(int(m.group(1)))),
        ("POST", r"^/subclaims/(\d+)/supersede$", lambda m: app.sub_supersede(int(m.group(1)), form)),
        ("POST", r"^/subclaims/(\d+)/cancel$", lambda m: app.sub_cancel(int(m.group(1)))),
        ("POST", r"^/subclaims/(\d+)/payments$", lambda m: app.sub_payment(int(m.group(1)), form)),
        (
            "POST",
            r"^/subclaims/(\d+)/payments/(\d+)/reverse$",
            lambda m: app.sub_payment_reverse(int(m.group(1)), int(m.group(2)), form),
        ),
    ]
