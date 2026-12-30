"""Architecture/observability documentation guard.

The architecture chapter (docs/architecture-and-observability.md)
must describe the observability the program really
has — health, metrics, structured logs, and local in-process error
tracking — and must not claim an external error-tracking service.
"""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EN_HEADING = "# Architecture and observability"


def chapter_text() -> str:
    english = (ROOT / "docs" / "architecture-and-observability.md").read_text(encoding="utf-8")
    assert english.count(EN_HEADING) == 1
    return english.split(EN_HEADING, 1)[1]


class ArchitectureDocsTest(unittest.TestCase):
    def test_section_exists_once_with_layers_and_money(self) -> None:
        section = chapter_text()
        for needle in (
            "SQLite",
            "Decimal",
            "domain",
            "store",
            "pages",
        ):
            self.assertIn(needle, section)

    def test_health_metrics_and_local_error_tracking_stated_honestly(self) -> None:
        section = chapter_text()
        for needle in (
            "GET /healthz",
            "GET /metrics",
            "Prometheus",
            "claimward_http_requests_total",
            "claimward_unexpected_errors_by_type_total",
            "claimward_database_up",
            "claimward_process_uptime_seconds",
            "the last 50 unexpected errors",
            "no external service",
            "no exception\n  message, form contents, or record name",
            "exception type only",
            "reset when the process restarts",
        ):
            self.assertIn(needle, section)
        # No external error-tracking service is used; do not claim one.
        for absent in ("Sentry", "Bugsnag", "Rollbar"):
            self.assertNotIn(absent, section)


if __name__ == "__main__":
    unittest.main()
