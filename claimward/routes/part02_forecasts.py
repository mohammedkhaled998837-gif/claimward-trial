"""Route table part 2 of 10, in the original dispatch order.

Sections: report, claim-events, advance-instalments, advance-guarantees, defects, snagging, qc-tests, wastage, preliminaries, retention-forecast, advance-forecast, tender-bids, transmittals, earned-value, claim-calendar, procurement, rate-variance, snags, extensions.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

Route = tuple[str, str, Callable[[re.Match[str]], tuple[int, str, bytes, dict[str, str]]]]


def routes(app: Any, form: dict[str, Any], files: dict[str, tuple[str, bytes]], query: dict[str, str]) -> list[Route]:
    return [
        ("GET", r"^/report$", lambda m: app.report_page(query)),
        ("GET", r"^/contracts/(\d+)/claim-events$", lambda m: app.claim_events_page(int(m.group(1)))),
        ("POST", r"^/contracts/(\d+)/claim-events$", lambda m: app.create_claim_event(int(m.group(1)), form)),
        ("POST", r"^/claim-events/(\d+)/lines$", lambda m: app.add_prolongation_line(int(m.group(1)), form)),
        ("POST", r"^/claim-events/(\d+)/decide$", lambda m: app.decide_claim_event(int(m.group(1)), form)),
        (
            "POST",
            r"^/claim-events/(\d+)/withdraw$",
            lambda m: app.claim_event_status(int(m.group(1)), form, "withdrawn"),
        ),
        (
            "POST",
            r"^/claim-events/(\d+)/reopen$",
            lambda m: app.claim_event_status(int(m.group(1)), form, "submitted"),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/advance-instalments$",
            lambda m: app.advance_instalments_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/advance-instalments$",
            lambda m: app.create_advance_instalment(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/advance-instalments/(\d+)/(correct|cancel|restore)$",
            lambda m: app.advance_instalment_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/advance-guarantees$",
            lambda m: app.create_advance_guarantee(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/advance-guarantees/(\d+)/(correct|cancel|restore)$",
            lambda m: app.advance_guarantee_action(int(m.group(1)), form, m.group(2)),
        ),
        ("GET", r"^/contracts/(\d+)/defects$", lambda m: app.defects_page(int(m.group(1)))),
        ("GET", r"^/contracts/(\d+)/snagging$", lambda m: app.snagging_page(int(m.group(1)))),
        ("GET", r"^/contracts/(\d+)/snagging\.csv$", lambda m: app.snagging_csv(int(m.group(1)))),
        ("POST", r"^/contracts/(\d+)/snagging$", lambda m: app.create_snag(int(m.group(1)), form)),
        ("GET", r"^/contracts/(\d+)/qc-tests$", lambda m: app.qc_tests_page(int(m.group(1)))),
        ("GET", r"^/contracts/(\d+)/qc-tests\.csv$", lambda m: app.qc_tests_csv(int(m.group(1)))),
        ("POST", r"^/contracts/(\d+)/qc-tests$", lambda m: app.create_qc_test(int(m.group(1)), form)),
        ("GET", r"^/contracts/(\d+)/wastage$", lambda m: app.wastage_page(int(m.group(1)))),
        ("GET", r"^/contracts/(\d+)/preliminaries$", lambda m: app.preliminaries_page(int(m.group(1)))),
        (
            "GET",
            r"^/contracts/(\d+)/preliminaries\.csv$",
            lambda m: app.preliminaries_csv(int(m.group(1))),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/preliminaries$",
            lambda m: app.create_preliminary(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/preliminaries/(\d+)/(correct|cancel|restore)$",
            lambda m: app.preliminary_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/retention-forecast$",
            lambda m: app.retention_forecast_page(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/retention-forecast\.csv$",
            lambda m: app.retention_forecast_csv(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/retention-forecast$",
            lambda m: app.create_retention_forecast(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/retention-forecast/(\d+)/(correct|cancel|restore)$",
            lambda m: app.retention_forecast_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/advance-forecast$",
            lambda m: app.advance_forecast_page(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/advance-forecast\.csv$",
            lambda m: app.advance_forecast_csv(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/advance-forecast$",
            lambda m: app.create_advance_forecast(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/advance-forecast/(\d+)/(correct|cancel|restore)$",
            lambda m: app.advance_forecast_action(int(m.group(1)), form, m.group(2)),
        ),
        ("GET", r"^/contracts/(\d+)/wastage\.csv$", lambda m: app.wastage_csv(int(m.group(1)))),
        ("POST", r"^/contracts/(\d+)/wastage$", lambda m: app.create_wastage(int(m.group(1)), form)),
        (
            "POST",
            r"^/wastage/(\d+)/(correct|cancel|restore)$",
            lambda m: app.wastage_action(int(m.group(1)), form, m.group(2)),
        ),
        ("GET", r"^/contracts/(\d+)/tender-bids$", lambda m: app.tender_bids_page(int(m.group(1)))),
        ("GET", r"^/contracts/(\d+)/tender-bids\.csv$", lambda m: app.tender_bids_csv(int(m.group(1)))),
        ("POST", r"^/contracts/(\d+)/tender-bids$", lambda m: app.create_tender_bid(int(m.group(1)), form)),
        (
            "POST",
            r"^/tender-bids/(\d+)/(award|unaward|correct|cancel|restore)$",
            lambda m: app.tender_bid_action(int(m.group(1)), form, m.group(2)),
        ),
        ("GET", r"^/contracts/(\d+)/transmittals$", lambda m: app.transmittals_page(int(m.group(1)), query)),
        ("GET", r"^/contracts/(\d+)/transmittals\.csv$", lambda m: app.transmittals_csv(int(m.group(1)), query)),
        ("POST", r"^/contracts/(\d+)/transmittals$", lambda m: app.create_transmittal(int(m.group(1)), form)),
        (
            "POST",
            r"^/transmittals/(\d+)/(acknowledge|withdraw-ack|correct|cancel|restore)$",
            lambda m: app.transmittal_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "POST",
            r"^/qc-tests/(\d+)/(result|correct|cancel|restore)$",
            lambda m: app.qc_test_action(int(m.group(1)), form, m.group(2)),
        ),
        ("GET", r"^/contracts/(\d+)/earned-value$", lambda m: app.earned_value_page(int(m.group(1)))),
        ("GET", r"^/contracts/(\d+)/earned-value\.csv$", lambda m: app.earned_value_csv(int(m.group(1)))),
        ("POST", r"^/contracts/(\d+)/earned-value$", lambda m: app.create_earned_value(int(m.group(1)), form)),
        (
            "POST",
            r"^/earned-value/(\d+)/(correct|cancel|restore)$",
            lambda m: app.earned_value_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/claim-calendar$",
            lambda m: app.claim_calendar_page(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/claim-calendar\.csv$",
            lambda m: app.claim_calendar_csv(int(m.group(1))),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/claim-calendar$",
            lambda m: app.create_claim_calendar(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/claim-calendar/(\d+)/(correct|cancel|restore)$",
            lambda m: app.claim_calendar_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/procurement$",
            lambda m: app.procurement_page(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/procurement\.csv$",
            lambda m: app.procurement_csv(int(m.group(1))),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/procurement$",
            lambda m: app.create_procurement(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/procurement/(\d+)/(correct|cancel|restore)$",
            lambda m: app.procurement_action(int(m.group(1)), form, m.group(2)),
        ),
        ("GET", r"^/contracts/(\d+)/rate-variance$", lambda m: app.rate_variance_page(int(m.group(1)))),
        (
            "GET",
            r"^/contracts/(\d+)/rate-variance\.csv$",
            lambda m: app.rate_variance_csv(int(m.group(1))),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/rate-variance$",
            lambda m: app.create_rate_variance(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/rate-variance/(\d+)/(correct|cancel|restore)$",
            lambda m: app.rate_variance_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "POST",
            r"^/snags/(\d+)/(ready|reinspect|withdraw|restore|reopen|correct)$",
            lambda m: app.snag_action(int(m.group(1)), form, m.group(2)),
        ),
        ("POST", r"^/contracts/(\d+)/defects$", lambda m: app.create_defect_notice(int(m.group(1)), form)),
        (
            "POST",
            r"^/defects/(\d+)/(certify|assess-cost|clear-cost|reopen|restore|withdraw)$",
            lambda m: app.defect_action(int(m.group(1)), form, m.group(2)),
        ),
        ("GET", r"^/contracts/(\d+)/extensions$", lambda m: app.extensions_page(int(m.group(1)))),
    ]
