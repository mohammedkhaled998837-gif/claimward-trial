"""Process metrics and local error tracking for the operator.

``GET /metrics`` renders the counters this process really
accumulated in Prometheus text exposition format: requests by
method and status, request duration, process uptime, whether the
database answers, and unexpected errors by exception type.

Unexpected errors are also kept locally, in this process only:
the last fifty, each as time, method, path with record ids
redacted, and exception type.  No external service is contacted,
and no exception message, form field, query string, or recorded
name is ever stored or rendered — an exception message can carry
a contractor's name, so only its type is kept.  The same fields go
to the structured log, so the operator can see that the program
failed, where, and how often, without any record data leaving the
machine.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from datetime import datetime, timezone

import structlog

log = structlog.get_logger("claimward")

_KNOWN_METHODS = frozenset({"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"})
_RECENT_ERRORS_KEPT = 50


# Route words the program itself puts in a path.  Anything else in a
# segment could be a recorded name, so it is never kept or logged;
# a future route word missing here only degrades to {seg}.
_ROUTE_WORDS = frozenset(
    {
        "acceleration-proposals",
        "accommodation-inspection",
        "adjudicator",
        "advance-forecast",
        "advance-guarantees",
        "advance-instalments",
        "advance-use",
        "alcohol-drugs",
        "approve",
        "archive",
        "area-activities",
        "area-permits",
        "arms-ammunition",
        "avoidable-costs",
        "award-notifications",
        "award-rejections",
        "bank-audits",
        "bank-sanctions",
        "beneficial-ownership",
        "bid-exchange-rates",
        "bid-securities",
        "bid-validity",
        "blasting",
        "bonds",
        "cancel",
        "cash-flow-forecasts",
        "certify",
        "cesmp-compliance",
        "child-labor",
        "claim-calendar",
        "claim-events",
        "claims",
        "close",
        "code-of-conduct",
        "commencement",
        "commissions",
        "community-liaison",
        "compensation-events",
        "completion-requests",
        "confirm",
        "consent-permit-compliance",
        "contract-documents",
        "contract-exchange-rates",
        "contracts",
        "correct",
        "cost-codes",
        "cost-positions",
        "currency-proportions",
        "cyber-security",
        "daywork-forms",
        "daywork-instructions",
        "deductions",
        "defect-checks",
        "defect-tests",
        "defects",
        "delete",
        "deliveries",
        "design-parts",
        "disorderly-conduct",
        "disputes",
        "download",
        "dust-control",
        "early-warnings",
        "earned-value",
        "edit",
        "employer-insurance",
        "employment-records",
        "environment",
        "environmentalist",
        "erosion-control",
        "ethics-requirements",
        "export.csv",
        "extensions",
        "extraction-areas",
        "final-accounts",
        "final-checklist",
        "foodstuffs",
        "forced-labor",
        "foreign-personnel",
        "frustration-events",
        "funeral-arrangements",
        "gender-metric",
        "grievances",
        "grievances-metric",
        "handover-documents",
        "health-safety",
        "health-services",
        "healthz",
        "hsmp-compliance",
        "import",
        "import-boq",
        "incident-notifications",
        "index-corrections",
        "induction-training",
        "insurance",
        "insurance-alterations",
        "insurance-claims",
        "insurance-conditions",
        "interpretation-queries",
        "items",
        "key-personnel",
        "labor-conditions",
        "landowner-agreements",
        "language-law",
        "ld-forecast",
        "ld-overpayments",
        "loan-suspensions",
        "local-labor",
        "materials",
        "measure-book",
        "measurement-sheets",
        "meeting-actions",
        "meetings",
        "metrics",
        "misprocurement",
        "mobilization",
        "new",
        "nominated-parties",
        "non-discrimination",
        "non-project-incidents",
        "ordered-delays",
        "other-contractors",
        "pay",
        "payments",
        "personnel-leave",
        "personnel-training",
        "pest-nuisance",
        "plant-hire",
        "pm-communications",
        "practice-classifications",
        "preliminaries",
        "preview",
        "print",
        "procurement",
        "program-reports",
        "progress-es-metrics",
        "progress-months",
        "project-vehicle-incidents",
        "purchase-orders",
        "qc-tests",
        "quarry-relocation",
        "rate-adjustment-cap",
        "rate-breakdowns",
        "rate-components",
        "rate-variance",
        "regulator-interactions",
        "reopen",
        "repairs",
        "repatriation",
        "report.csv",
        "restore",
        "retention-forecast",
        "retention-substitutions",
        "return",
        "reverse",
        "risk-events",
        "road-safety",
        "safety-officer",
        "sanctioned-participation",
        "sea-sh-prevention-training",
        "seash-compliance",
        "seash-declarations",
        "sectional-completion",
        "securities",
        "sensitization-training",
        "settings",
        "signage",
        "site-access",
        "site-data",
        "site-diary",
        "site-findings",
        "site-possession",
        "site-property",
        "site-security",
        "snags",
        "sociologist",
        "spill-cleanups",
        "staff-facilities",
        "stakeholders",
        "statement.csv",
        "subclaims",
        "subcontract-approvals",
        "subcontractors",
        "submit",
        "supplier-invoices",
        "suppliers",
        "tax-adjustments",
        "temporary-works",
        "tender-bids",
        "termination-payments",
        "terminations",
        "toolbox-talks",
        "transmittals",
        "tree-plantings",
        "unarchive",
        "unpriced-items",
        "unresolved-es-issues",
        "upload",
        "value-engineering",
        "variation-decisions",
        "variation-programs",
        "variation-quotations",
        "variation-rates",
        "variations",
        "vehicle-condition",
        "wastage",
        "waste-management",
        "water-supply",
        "water-swamp-protection",
        "withdraw",
        "withholdings",
        "work-permits",
        "worker-accommodations",
        "worker-ppe",
        "workers-organizations",
    }
)


def redact_path(path: str) -> str:
    """Route shape only: ids and unknown segments replaced."""
    parts = path.split("/")
    kept: list[str] = []
    for part in parts:
        if not part:
            kept.append(part)
        elif part.isdigit():
            kept.append("{id}")
        elif part in _ROUTE_WORDS:
            kept.append(part)
        else:
            kept.append("{seg}")
    return "/".join(kept) or "/"


class Metrics:
    """In-process request counters and recent errors, thread-safe."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._started = time.monotonic()
        self._requests: dict[tuple[str, int], int] = {}
        self._errors_by_type: dict[str, int] = {}
        self._recent_errors: deque[dict[str, str]] = deque(maxlen=_RECENT_ERRORS_KEPT)
        self._duration_seconds_total = 0.0
        self._duration_count = 0

    def record_request(self, method: str, status: int, duration_seconds: float) -> None:
        label = method if method in _KNOWN_METHODS else "OTHER"
        with self._lock:
            key = (label, status)
            self._requests[key] = self._requests.get(key, 0) + 1
            self._duration_seconds_total += duration_seconds
            self._duration_count += 1

    def record_unexpected_error(self, method: str, path: str, exc: BaseException) -> None:
        """Keep type/method/redacted path only — never the message."""
        entry = {
            "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "method": method if method in _KNOWN_METHODS else "OTHER",
            "path": redact_path(path),
            "type": type(exc).__name__,
        }
        with self._lock:
            self._errors_by_type[entry["type"]] = self._errors_by_type.get(entry["type"], 0) + 1
            self._recent_errors.append(entry)
        log.error("unexpected_error", **entry)

    def recent_errors(self) -> list[dict[str, str]]:
        """The last unexpected errors kept locally, oldest first."""
        with self._lock:
            return [dict(entry) for entry in self._recent_errors]

    def render(self, database_up: bool, schema_version: int | None) -> str:
        """Prometheus text exposition of the current counters."""
        with self._lock:
            requests = sorted(self._requests.items())
            errors_by_type = sorted(self._errors_by_type.items())
            duration_total = self._duration_seconds_total
            duration_count = self._duration_count
        uptime = time.monotonic() - self._started
        lines = [
            "# HELP claimward_http_requests_total Requests served by method/status.",
            "# TYPE claimward_http_requests_total counter",
        ]
        for (method, status), count in requests:
            lines.append(f'claimward_http_requests_total{{method="{method}",status="{status}"}} {count}')
        lines += [
            "# HELP claimward_unexpected_errors_total Unexpected-error requests.",
            "# TYPE claimward_unexpected_errors_total counter",
            f"claimward_unexpected_errors_total {sum(count for _, count in errors_by_type)}",
            "# HELP claimward_unexpected_errors_by_type_total Unexpected errors by exception type.",
            "# TYPE claimward_unexpected_errors_by_type_total counter",
        ]
        for error_type, count in errors_by_type:
            lines.append(f'claimward_unexpected_errors_by_type_total{{type="{error_type}"}} {count}')
        lines += [
            "# HELP claimward_http_request_duration_seconds Request duration.",
            "# TYPE claimward_http_request_duration_seconds summary",
            f"claimward_http_request_duration_seconds_sum {duration_total:.6f}",
            f"claimward_http_request_duration_seconds_count {duration_count}",
            "# HELP claimward_database_up 1 when the database answers a trivial query.",
            "# TYPE claimward_database_up gauge",
            f"claimward_database_up {1 if database_up else 0}",
        ]
        if schema_version is not None:
            lines += [
                "# HELP claimward_database_schema_version SQLite user_version of the database.",
                "# TYPE claimward_database_schema_version gauge",
                f"claimward_database_schema_version {schema_version}",
            ]
        lines += [
            "# HELP claimward_process_uptime_seconds Process uptime seconds.",
            "# TYPE claimward_process_uptime_seconds gauge",
            f"claimward_process_uptime_seconds {uptime:.3f}",
        ]
        return "\n".join(lines) + "\n"
