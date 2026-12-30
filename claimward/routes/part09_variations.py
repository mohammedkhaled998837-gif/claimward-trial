"""Route table part 9 of 10, in the original dispatch order.

Sections: consent-permit-compliance, seash-declarations, unpriced-items, rate-breakdowns, variation-programs, variation-rates, rate-components, completion-requests, rate-adjustment-cap, incident-notifications, employment-records, variation-quotations, variation-decisions, final-accounts, cyber-security, compensation-events, employer-insurance, local-labor, personnel-training, labor-conditions, staff-facilities, code-of-conduct.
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
            r"^/contracts/(\d+)/consent-permit-compliance$",
            lambda m: app.consent_permit_compliance_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/consent-permit-compliance$",
            lambda m: app.create_consent_permit_compliance(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/consent-permit-compliance/(\d+)/(correct|cancel|restore)$",
            lambda m: app.consent_permit_compliance_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/seash-declarations$",
            lambda m: app.seash_declarations_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/seash-declarations$",
            lambda m: app.create_seash_declaration(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/seash-declarations/(\d+)/(correct|cancel|restore)$",
            lambda m: app.seash_declaration_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/unpriced-items$",
            lambda m: app.unpriced_items_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/unpriced-items$",
            lambda m: app.create_unpriced_items(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/unpriced-items/(\d+)/(correct|cancel|restore)$",
            lambda m: app.unpriced_items_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/rate-breakdowns$",
            lambda m: app.rate_breakdowns_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/rate-breakdowns$",
            lambda m: app.create_rate_breakdowns(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/rate-breakdowns/(\d+)/(correct|cancel|restore)$",
            lambda m: app.rate_breakdowns_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/variation-programs$",
            lambda m: app.variation_programs_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/variation-programs$",
            lambda m: app.create_variation_programs(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/variation-programs/(\d+)/(correct|cancel|restore)$",
            lambda m: app.variation_programs_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/variation-rates$",
            lambda m: app.variation_rates_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/variation-rates$",
            lambda m: app.create_variation_rates(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/variation-rates/(\d+)/(correct|cancel|restore)$",
            lambda m: app.variation_rates_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/variation-rates/buildup\.csv$",
            lambda m: app.variation_rate_buildup_csv(int(m.group(1))),
        ),
        (
            "POST",
            r"^/variation-rates/(\d+)/components$",
            lambda m: app.create_rate_component(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/rate-components/(\d+)/(correct|cancel|restore)$",
            lambda m: app.rate_component_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/completion-requests$",
            lambda m: app.completion_requests_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/completion-requests$",
            lambda m: app.create_completion_requests(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/completion-requests/(\d+)/(correct|cancel|restore)$",
            lambda m: app.completion_requests_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/rate-adjustment-cap$",
            lambda m: app.rate_adjustment_cap_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/rate-adjustment-cap$",
            lambda m: app.create_rate_adjustment_cap(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/rate-adjustment-cap/(\d+)/(correct|cancel|restore)$",
            lambda m: app.rate_adjustment_cap_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/incident-notifications$",
            lambda m: app.incident_notifications_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/incident-notifications$",
            lambda m: app.create_incident_notification(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/incident-notifications/(\d+)/(correct|cancel|restore)$",
            lambda m: app.incident_notification_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/employment-records$",
            lambda m: app.employment_records_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/employment-records$",
            lambda m: app.create_employment_record(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/employment-records/(\d+)/(correct|cancel|restore)$",
            lambda m: app.employment_record_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/variation-quotations$",
            lambda m: app.variation_quotations_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/variation-quotations$",
            lambda m: app.create_variation_quotation(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/variation-quotations/(\d+)/(correct|cancel|restore)$",
            lambda m: app.variation_quotation_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/variation-decisions$",
            lambda m: app.variation_decisions_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/variation-decisions$",
            lambda m: app.create_variation_decision(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/variation-decisions/(\d+)/(correct|cancel|restore)$",
            lambda m: app.variation_decision_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/final-accounts$",
            lambda m: app.final_accounts_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/final-accounts$",
            lambda m: app.create_final_account(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/final-accounts/(\d+)/(correct|cancel|restore)$",
            lambda m: app.final_account_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/cyber-security$",
            lambda m: app.cyber_security_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/cyber-security$",
            lambda m: app.create_cyber_security(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/cyber-security/(\d+)/(correct|cancel|restore)$",
            lambda m: app.cyber_security_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/compensation-events$",
            lambda m: app.compensation_events_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/compensation-events$",
            lambda m: app.create_compensation_event(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/compensation-events/(\d+)/(correct|cancel|restore)$",
            lambda m: app.compensation_event_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/employer-insurance$",
            lambda m: app.employer_insurance_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/employer-insurance$",
            lambda m: app.create_employer_insurance(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/employer-insurance/(\d+)/(correct|cancel|restore)$",
            lambda m: app.employer_insurance_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/local-labor$",
            lambda m: app.local_labor_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/local-labor$",
            lambda m: app.create_local_labor(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/local-labor/(\d+)/(correct|cancel|restore)$",
            lambda m: app.local_labor_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/personnel-training$",
            lambda m: app.personnel_training_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/personnel-training$",
            lambda m: app.create_personnel_training(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/personnel-training/(\d+)/(correct|cancel|restore)$",
            lambda m: app.personnel_training_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/labor-conditions$",
            lambda m: app.labor_conditions_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/labor-conditions$",
            lambda m: app.create_labor_condition(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/labor-conditions/(\d+)/(correct|cancel|restore)$",
            lambda m: app.labor_condition_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/staff-facilities$",
            lambda m: app.staff_facilities_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/staff-facilities$",
            lambda m: app.create_staff_facility(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/staff-facilities/(\d+)/(correct|cancel|restore)$",
            lambda m: app.staff_facility_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/code-of-conduct$",
            lambda m: app.code_of_conduct_page(int(m.group(1)), query),
        ),
    ]
