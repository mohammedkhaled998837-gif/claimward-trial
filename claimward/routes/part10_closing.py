"""Route table part 10 of 10, in the original dispatch order.

Sections: code-of-conduct, key-personnel, commissions, signage, loan-suspensions, environment, health-safety, terminations, contract-documents, termination-payments, language-law, frustration-events, value-engineering, advance-use, final-checklist, portfolio, workload, payments, archive, delete.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

Route = tuple[str, str, Callable[[re.Match[str]], tuple[int, str, bytes, dict[str, str]]]]


def routes(app: Any, form: dict[str, Any], files: dict[str, tuple[str, bytes]], query: dict[str, str]) -> list[Route]:
    return [
        (
            "POST",
            r"^/contracts/(\d+)/code-of-conduct$",
            lambda m: app.create_code_of_conduct_record(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/code-of-conduct/(\d+)/(sign|withdraw-signature|correct|cancel|restore)$",
            lambda m: app.code_of_conduct_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/key-personnel$",
            lambda m: app.key_personnel_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/key-personnel$",
            lambda m: app.create_key_personnel(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/key-personnel/(\d+)/(decision|removal|correct|withdraw-decision|withdraw-removal|cancel|restore)$",
            lambda m: app.key_personnel_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/commissions$",
            lambda m: app.commissions_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/commissions$",
            lambda m: app.create_commission(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/commissions/(\d+)/(record-paid|withdraw-paid|correct|cancel|restore)$",
            lambda m: app.commission_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/signage$",
            lambda m: app.signage_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/signage$",
            lambda m: app.create_signage(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/signage/(\d+)/(approve|withdraw-approval|remove|withdraw-removal|correct|cancel|restore)$",
            lambda m: app.signage_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/loan-suspensions$",
            lambda m: app.loan_suspensions_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/loan-suspensions$",
            lambda m: app.create_loan_suspension(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/loan-suspensions/(\d+)/(notify|record-sums|termination-notice|withdraw-notification|withdraw-sums|withdraw-notice|correct|cancel|restore)$",
            lambda m: app.loan_suspension_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/environment$",
            lambda m: app.environment_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/environment$",
            lambda m: app.create_environment(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/environment/(\d+)/(agree-remedy|complete-remedy|withdraw-agreement|withdraw-completion|correct|cancel|restore)$",
            lambda m: app.environment_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/health-safety$",
            lambda m: app.health_safety_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/health-safety$",
            lambda m: app.create_health_safety(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/health-safety/(\d+)/(approve-manual|withdraw-approval|complete|withdraw-completion|record-return|withdraw-return|correct|cancel|restore)$",
            lambda m: app.health_safety_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/terminations$",
            lambda m: app.terminations_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/terminations$",
            lambda m: app.create_termination(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/terminations/(\d+)/(pm-decide|withdraw-pm-decision|terminate|withdraw-termination|duty|withdraw-duty|correct|cancel|restore)$",
            lambda m: app.termination_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/contract-documents$",
            lambda m: app.contract_documents_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/contract-documents$",
            lambda m: app.create_contract_document(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/contract-documents/conflict$",
            lambda m: app.contract_document_conflict(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/contract-documents/(\d+)/(correct|cancel|restore)$",
            lambda m: app.contract_document_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/termination-payments$",
            lambda m: app.termination_payments_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/termination-payments$",
            lambda m: app.create_termination_payment(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/termination-payments/(\d+)/(correct|cancel|restore)$",
            lambda m: app.termination_payment_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/language-law$",
            lambda m: app.language_law_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/language-law$",
            lambda m: app.create_language_law(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/language-law/(\d+)/(correct|cancel|restore)$",
            lambda m: app.language_law_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/frustration-events$",
            lambda m: app.frustration_events_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/frustration-events$",
            lambda m: app.create_frustration_event(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/frustration-events/(\d+)/(correct|cancel|restore)$",
            lambda m: app.frustration_event_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/value-engineering$",
            lambda m: app.value_engineering_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/value-engineering$",
            lambda m: app.create_value_engineering(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/value-engineering/(\d+)/(correct|cancel|restore)$",
            lambda m: app.value_engineering_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/advance-use$",
            lambda m: app.advance_use_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/advance-use$",
            lambda m: app.create_advance_use(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/advance-use/(\d+)/(correct|cancel|restore)$",
            lambda m: app.advance_use_action(int(m.group(1)), form, m.group(2)),
        ),
        ("GET", r"^/contracts/(\d+)/final-checklist$", lambda m: app.final_checklist_page(int(m.group(1)), query)),
        (
            "POST",
            r"^/contracts/(\d+)/final-checklist/([a-z_]+)$",
            lambda m: app.final_checklist_update(int(m.group(1)), m.group(2), form),
        ),
        ("GET", r"^/portfolio$", lambda m: app.portfolio_page(query)),
        ("GET", r"^/portfolio\.csv$", lambda m: app.portfolio_csv(query)),
        ("GET", r"^/workload$", lambda m: app.workload_page(query)),
        ("POST", r"^/contracts/(\d+)/payments$", lambda m: app.record_payment(int(m.group(1)), form)),
        (
            "POST",
            r"^/contracts/(\d+)/payments/(\d+)/reverse$",
            lambda m: app.reverse_payment(int(m.group(1)), int(m.group(2)), form),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/payments/(\d+)/correct$",
            lambda m: app.correct_payment(int(m.group(1)), int(m.group(2)), form),
        ),
        ("POST", r"^/contracts/(\d+)/archive$", lambda m: app.archive_contract(int(m.group(1)), form)),
        ("POST", r"^/contracts/(\d+)/delete$", lambda m: app.delete_contract(int(m.group(1)))),
    ]
