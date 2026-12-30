"""Route table part 3 of 10, in the original dispatch order.

Sections: extensions, cash-flow-forecasts, cost-positions, cost-position, cash-receipts, aging, certificates, vo-aging, early-warnings, meetings, meeting-actions, site-possession, adjudicator, site-access, pm-communications, mobilization, site-security, securities, handover-documents, program-reports, progress-months, dayworks, daywork-instructions, daywork-forms, insurance, insurance-claims.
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
            r"^/contracts/(\d+)/extensions\.csv$",
            lambda m: app.extensions_csv(int(m.group(1))),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/extensions$",
            lambda m: app.create_completion_extension(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/extensions/(\d+)/(cancel|restore)$",
            lambda m: app.extension_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/cash-flow-forecasts$",
            lambda m: app.cash_flow_forecasts_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/cash-flow-forecasts$",
            lambda m: app.create_cash_flow_forecast(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/cash-flow-forecasts/(\d+)/(cancel|restore)$",
            lambda m: app.cash_flow_forecast_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/cost-positions$",
            lambda m: app.create_cost_position(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/cost-positions/(\d+)/(cancel|restore)$",
            lambda m: app.cost_position_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/cost-position\.csv$",
            lambda m: app.cost_position_csv(int(m.group(1))),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/cash-receipts\.csv$",
            lambda m: app.cash_receipts_csv(int(m.group(1))),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/aging$",
            lambda m: app.aging_page(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/aging\.csv$",
            lambda m: app.aging_csv(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/certificates$",
            lambda m: app.certificates_page(int(m.group(1))),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/certificates\.csv$",
            lambda m: app.certificates_csv(int(m.group(1))),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/vo-aging$",
            lambda m: app.vo_aging_page(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/vo-aging\.csv$",
            lambda m: app.vo_aging_csv(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/early-warnings$",
            lambda m: app.early_warnings_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/early-warnings$",
            lambda m: app.create_early_warning(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/early-warnings/(\d+)/(estimate|withdraw-estimate|instruction|withdraw-instruction|correct|cancel|restore)$",
            lambda m: app.early_warning_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/meetings$",
            lambda m: app.meetings_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/meetings$",
            lambda m: app.create_meeting(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/meetings/(\d+)/(record|withdraw-record|actions|correct|cancel|restore)$",
            lambda m: app.meeting_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "POST",
            r"^/meeting-actions/(\d+)/(done|withdraw-done|correct|cancel|restore)$",
            lambda m: app.meeting_action_item(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/meetings\.csv$",
            lambda m: app.meetings_csv(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/site-possession$",
            lambda m: app.site_possession_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/site-possession$",
            lambda m: app.create_site_possession(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/site-possession/(\d+)/(given|withdraw-given|correct|cancel|restore)$",
            lambda m: app.site_possession_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/adjudicator$",
            lambda m: app.adjudicator_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/adjudicator$",
            lambda m: app.create_adjudicator_appointment(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/adjudicator/(\d+)/(request|withdraw-request|appoint|withdraw-appointment|correct|cancel|restore)$",
            lambda m: app.adjudicator_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/site-access$",
            lambda m: app.site_access_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/site-access$",
            lambda m: app.create_site_access_event(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/site-access/(\d+)/(complete|withdraw-completion|correct|cancel|restore)$",
            lambda m: app.site_access_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/pm-communications$",
            lambda m: app.pm_communications_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/pm-communications$",
            lambda m: app.create_pm_communication(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/pm-communications/(\d+)/(deliver|withdraw-delivery|correct|cancel|restore)$",
            lambda m: app.pm_communication_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/mobilization$",
            lambda m: app.mobilization_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/mobilization$",
            lambda m: app.create_mobilization_submission(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/mobilization/(\d+)/(decision|withdraw-decision|mobilized|withdraw-mobilized|correct|cancel|restore)$",
            lambda m: app.mobilization_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/site-security$",
            lambda m: app.site_security_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/site-security$",
            lambda m: app.create_site_security_record(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/site-security/(\d+)/(decision|withdraw-decision|check|withdraw-check|training|withdraw-training|correct|cancel|restore)$",
            lambda m: app.site_security_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/securities$",
            lambda m: app.securities_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/securities$",
            lambda m: app.create_security(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/securities/(\d+)/(correct|cancel|restore)$",
            lambda m: app.security_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/handover-documents$",
            lambda m: app.handover_documents_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/handover-documents$",
            lambda m: app.create_handover_document(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/handover-documents/(\d+)/(supply|approve|withdraw-approval|withdraw-supply|cancel|restore)$",
            lambda m: app.handover_document_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/program-reports$",
            lambda m: app.program_reports_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/program-reports$",
            lambda m: app.create_program_report(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/program-reports/(\d+)/(approve|withdraw-approval|cancel|restore)$",
            lambda m: app.program_report_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/program-reports/progress\.csv$",
            lambda m: app.monthly_progress_csv(int(m.group(1))),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/program-reports/progress$",
            lambda m: app.create_monthly_progress(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/progress-months/(\d+)/(correct|cancel|restore)$",
            lambda m: app.monthly_progress_action(int(m.group(1)), form, m.group(2)),
        ),
        ("GET", r"^/contracts/(\d+)/dayworks$", lambda m: app.dayworks_page(int(m.group(1)))),
        ("GET", r"^/contracts/(\d+)/dayworks\.csv$", lambda m: app.dayworks_csv(int(m.group(1)))),
        (
            "POST",
            r"^/contracts/(\d+)/dayworks$",
            lambda m: app.create_daywork_instruction(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/daywork-instructions/(\d+)/(cancel|restore)$",
            lambda m: app.daywork_instruction_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "POST",
            r"^/daywork-instructions/(\d+)/forms$",
            lambda m: app.create_daywork_form(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/daywork-forms/(\d+)/(sign|unsign|cancel|restore)$",
            lambda m: app.daywork_form_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/insurance$",
            lambda m: app.insurance_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/insurance$",
            lambda m: app.create_insurance_policy(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/insurance/(\d+)/(correct|cancel|restore)$",
            lambda m: app.insurance_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/insurance-claims$",
            lambda m: app.create_insurance_claim(int(m.group(1)), form),
        ),
    ]
