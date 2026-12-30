"""Architecture/observability documentation guard.

The README section must describe the observability the program really
has — health, metrics, structured logs, and local in-process error
tracking — and must not claim an external error-tracking service.
"""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADING = "## المعمارية والمراقبة — Architecture and observability"


class ArchitectureDocsTest(unittest.TestCase):
    def test_section_exists_once_with_layers_and_money(self) -> None:
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertEqual(text.count(HEADING), 1)
        section = text.split(HEADING, 1)[1].split("\n## ", 1)[0]
        for needle in (
            "SQLite",
            "Decimal",
            "domain",
            "store",
            "pages",
        ):
            self.assertIn(needle, section)

    def test_health_metrics_and_local_error_tracking_stated_honestly(self) -> None:
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertEqual(text.count(HEADING), 1)
        section = text.split(HEADING, 1)[1].split("\n## ", 1)[0]
        for needle in (
            "GET /healthz",
            "GET /metrics",
            "Prometheus",
            "claimward_http_requests_total",
            "claimward_unexpected_errors_by_type_total",
            "claimward_database_up",
            "claimward_process_uptime_seconds",
            "آخر 50",
            "the last 50",
            "no external service",
            "من غير خدمة خارجية",
            "exception type only",
            "بنوع الاستثناء بس",
        ):
            self.assertIn(needle, section)
        # No external error-tracking service is used; do not claim one.
        for absent in ("Sentry", "Bugsnag", "Rollbar"):
            self.assertNotIn(absent, section)


if __name__ == "__main__":
    unittest.main()
