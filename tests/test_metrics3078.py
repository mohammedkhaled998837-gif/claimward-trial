"""Operator metrics and local error tracking: counts only, no record data."""

from __future__ import annotations

import unittest

from claimward.store import Store
from claimward.web import App

HOST = {"Host": "127.0.0.1"}


class Metrics3078Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.app = App(Store(":memory:"))

    def test_metrics_counts_requests_by_method_and_status(self) -> None:
        self.assertEqual(self.app.handle("GET", "/", headers=HOST)[0], 200)
        self.assertEqual(self.app.handle("GET", "/nope", headers=HOST)[0], 404)
        status, content_type, payload, _ = self.app.handle("GET", "/metrics", headers=HOST)
        self.assertEqual(status, 200)
        self.assertIn("text/plain", content_type)
        body = payload.decode()
        self.assertIn('claimward_http_requests_total{method="GET",status="200"} 1', body)
        self.assertIn('claimward_http_requests_total{method="GET",status="404"} 1', body)
        self.assertIn("claimward_unexpected_errors_total 0", body)
        self.assertIn("claimward_database_up 1", body)
        self.assertIn("claimward_process_uptime_seconds", body)

    def test_metrics_refuses_foreign_host(self) -> None:
        status, _, _, _ = self.app.handle("GET", "/metrics", headers={"Host": "evil.example"})
        self.assertEqual(status, 403)

    def test_unexpected_error_named_500_counted_without_secret(self) -> None:
        secret = "SecretContractorName-xyz"

        def boom() -> tuple[int, str, bytes, dict[str, str]]:
            raise RuntimeError(f"failed for {secret}")

        self.app.home = boom
        status, _, payload, _ = self.app.handle("GET", "/", headers=HOST)
        self.assertEqual(status, 500)
        self.assertNotIn(secret.encode(), payload)
        self.assertIn(b"unexpected error", payload)
        _, _, payload, _ = self.app.handle("GET", "/metrics", headers=HOST)
        body = payload.decode()
        self.assertIn('claimward_unexpected_errors_by_type_total{type="RuntimeError"} 1', body)
        self.assertIn("claimward_unexpected_errors_total 1", body)
        self.assertNotIn(secret, body)
        recent = self.app.metrics.recent_errors()
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0]["type"], "RuntimeError")
        self.assertEqual(recent[0]["method"], "GET")
        self.assertEqual(recent[0]["path"], "/")
        self.assertNotIn(secret, str(recent))


if __name__ == "__main__":
    unittest.main()


class RedactPath3088Tests(unittest.TestCase):
    def test_name_segment_never_kept(self) -> None:
        from claimward.observability import redact_path

        self.assertEqual(redact_path("/contracts/42/materials"), "/contracts/{id}/materials")
        self.assertEqual(redact_path("/contracts/SecretXYZ/materials"), "/contracts/{seg}/materials")
        self.assertEqual(redact_path("/secretxyz"), "/{seg}")
