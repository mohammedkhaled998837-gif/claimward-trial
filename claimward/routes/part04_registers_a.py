"""Route table part 4 of 10, in the original dispatch order.

Sections: insurance-claims, defect-tests, defect-checks, repairs, subcontract-approvals, ordered-delays, temporary-works, site-findings, disputes, other-contractors, site-data, stakeholders, suppliers, tax-adjustments, risk-events, bid-exchange-rates, design-parts, grievances, disorderly-conduct, pest-nuisance, child-labor.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

Route = tuple[str, str, Callable[[re.Match[str]], tuple[int, str, bytes, dict[str, str]]]]


def routes(app: Any, form: dict[str, Any], files: dict[str, tuple[str, bytes]], query: dict[str, str]) -> list[Route]:
    return [
        (
            "GET",
            r"^/contracts/(\d+)/insurance-claims\.csv$",
            lambda m: app.insurance_claims_csv(int(m.group(1))),
        ),
        (
            "POST",
            r"^/insurance-claims/(\d+)/(recovery|correct|cancel|restore)$",
            lambda m: app.insurance_claim_action(int(m.group(1)), form, m.group(2)),
        ),
        ("GET", r"^/contracts/(\d+)/defect-tests$", lambda m: app.defect_tests_page(int(m.group(1)))),
        (
            "POST",
            r"^/contracts/(\d+)/defect-tests$",
            lambda m: app.create_defect_test(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/defect-tests/(\d+)/(result|withdraw-result|cancel|restore)$",
            lambda m: app.defect_test_action(int(m.group(1)), form, m.group(2)),
        ),
        ("GET", r"^/contracts/(\d+)/defect-checks$", lambda m: app.defect_checks_page(int(m.group(1)))),
        (
            "POST",
            r"^/contracts/(\d+)/defect-checks$",
            lambda m: app.create_defect_check(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/defect-checks/(\d+)/(outcome|withdraw-outcome|cancel|restore)$",
            lambda m: app.defect_check_action(int(m.group(1)), form, m.group(2)),
        ),
        ("GET", r"^/contracts/(\d+)/repairs$", lambda m: app.repairs_page(int(m.group(1)))),
        (
            "POST",
            r"^/contracts/(\d+)/repairs$",
            lambda m: app.create_repair(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/repairs/(\d+)/(remedy|withdraw-remedy|cancel|restore)$",
            lambda m: app.repair_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/subcontract-approvals$",
            lambda m: app.subcontract_approvals_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/subcontract-approvals$",
            lambda m: app.create_subcontract_approval(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/subcontract-approvals/(\d+)/(declaration|withdraw-declaration|decision|withdraw-decision|cancel|restore)$",
            lambda m: app.subcontract_approval_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/ordered-delays$",
            lambda m: app.ordered_delays_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/ordered-delays$",
            lambda m: app.create_ordered_delay(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/ordered-delays/(\d+)/(resume|withdraw-resume|cancel|restore)$",
            lambda m: app.ordered_delay_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/temporary-works$",
            lambda m: app.temporary_works_page(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/temporary-works\.csv$",
            lambda m: app.temporary_works_csv(int(m.group(1))),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/temporary-works/import$",
            lambda m: app.import_temporary_works(int(m.group(1)), form, files),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/temporary-works$",
            lambda m: app.create_temporary_work(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/temporary-works/(\d+)/(decision|withdraw-decision|third-party|withdraw-third-party|cancel|restore)$",
            lambda m: app.temporary_works_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/site-findings$",
            lambda m: app.site_findings_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/site-findings$",
            lambda m: app.create_site_finding(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/site-findings/(\d+)/(notify|instruct|custody|withdraw-notification|withdraw-instruction|withdraw-custody|cancel|restore)$",
            lambda m: app.site_finding_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/disputes$",
            lambda m: app.disputes_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/disputes$",
            lambda m: app.create_dispute(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/disputes/(\d+)/(refer|decide|arbitrate|cost|withdraw-referral|withdraw-decision|withdraw-arbitration|withdraw-cost|cancel|restore)$",
            lambda m: app.dispute_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/other-contractors$",
            lambda m: app.other_contractors_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/other-contractors$",
            lambda m: app.create_other_contractor(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/other-contractors/(\d+)/(start|finish|modify|correct|withdraw-start|withdraw-finish|withdraw-modification|cancel|restore)$",
            lambda m: app.other_contractor_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/site-data$",
            lambda m: app.site_data_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/site-data$",
            lambda m: app.create_site_data(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/site-data/(\d+)/(examine|withdraw-examination|correct|cancel|restore)$",
            lambda m: app.site_data_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/stakeholders$",
            lambda m: app.stakeholders_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/stakeholders$",
            lambda m: app.create_stakeholder_request(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/stakeholders/(\d+)/(fulfil|withdraw-fulfilment|correct|cancel|restore)$",
            lambda m: app.stakeholder_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/suppliers$",
            lambda m: app.suppliers_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/suppliers$",
            lambda m: app.create_supplier(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/suppliers/(\d+)/(require-remedy|remedied|substitute|correct|withdraw-remedy|withdraw-remedied|withdraw-substitution|cancel|restore)$",
            lambda m: app.supplier_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/tax-adjustments$",
            lambda m: app.tax_adjustments_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/tax-adjustments$",
            lambda m: app.create_tax_adjustment(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/tax-adjustments/(\d+)/(adjust|withdraw-adjustment|correct|cancel|restore)$",
            lambda m: app.tax_adjustment_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/risk-events$",
            lambda m: app.risk_events_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/risk-events$",
            lambda m: app.create_risk_event(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/risk-events/(\d+)/(rectify|withdraw-rectification|correct|cancel|restore)$",
            lambda m: app.risk_event_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/bid-exchange-rates$",
            lambda m: app.bid_exchange_rates_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/bid-exchange-rates$",
            lambda m: app.create_bid_exchange_rate(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/bid-exchange-rates/(\d+)/(correct|cancel|restore)$",
            lambda m: app.bid_exchange_rate_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/design-parts$",
            lambda m: app.design_parts_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/design-parts$",
            lambda m: app.create_design_part(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/design-parts/(\d+)/(correct|cancel|restore)$",
            lambda m: app.design_part_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/grievances$",
            lambda m: app.grievances_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/grievances$",
            lambda m: app.create_grievance(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/grievances/(\d+)/(correct|cancel|restore)$",
            lambda m: app.grievance_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/disorderly-conduct$",
            lambda m: app.disorderly_conduct_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/disorderly-conduct$",
            lambda m: app.create_disorderly_conduct(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/disorderly-conduct/(\d+)/(correct|cancel|restore)$",
            lambda m: app.disorderly_conduct_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/pest-nuisance$",
            lambda m: app.pest_nuisance_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/pest-nuisance$",
            lambda m: app.create_pest_nuisance(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/pest-nuisance/(\d+)/(correct|cancel|restore)$",
            lambda m: app.pest_nuisance_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/child-labor$",
            lambda m: app.child_labor_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/child-labor$",
            lambda m: app.create_child_labor(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/child-labor/(\d+)/(correct|cancel|restore)$",
            lambda m: app.child_labor_action(int(m.group(1)), form, m.group(2)),
        ),
    ]
