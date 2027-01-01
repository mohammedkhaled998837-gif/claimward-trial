"""Local web UI for Claimward (stdlib only).

Program text is English; Arabic names, notes and files entered as data
are kept exactly as written.  Every percentage, rate and rule shown on a
claim comes from the contract settings the user entered; the forms ask
for them explicitly and preselect nothing.
"""

from __future__ import annotations

import re
import secrets
import threading
import time
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qs, urlparse

if TYPE_CHECKING:
    from .store import Store

from .observability import Metrics
from .pages.common import Files as Files
from .pages.common import Form as Form
from .pages.common import PageHost as PageHost
from .pages.common import Query as Query
from .pages.common import Response as Response
from .pages.common import Row as Row
from .pages.common import _add_months as _add_months
from .pages.common import error_page
from .pages.error_retry import with_retry_form
from .routes import build_routes
from .web_http import parse_body as parse_body
from .web_http import parse_multipart as parse_multipart
from .web_mixins import PageMixins
from .web_security import WebSecurityMixin, target_authority_problem


class App(
    WebSecurityMixin,
    PageMixins,
):
    def __init__(self, store: Store) -> None:
        self.store = store
        self.metrics = Metrics()
        self.csrf_token = secrets.token_hex(32)
        self._lock = threading.Lock()

    def handle(
        self,
        method: str,
        raw_path: str,
        form: dict[str, Any] | None = None,
        files: dict[str, tuple[str, bytes]] | None = None,
        headers: dict[str, Any] | None = None,
    ) -> tuple[int, str, bytes, dict[str, str]]:
        started = time.monotonic()
        try:
            with self._lock:
                response = self._handle(method, raw_path, form, files, headers)
        except Exception as exc:
            # An unexpected failure is a named 500 the user can act
            # on, counted locally by type only (see observability):
            # never a dropped connection, never the exception
            # message, which can carry a recorded name.
            self.metrics.record_unexpected_error(method, urlparse(raw_path).path, exc)
            response = self._inject_csrf(
                error_page(
                    [
                        "unexpected error in the program; the request did "
                        "not finish. Check the record before sending it "
                        "again; the error was counted locally at /metrics "
                        "by type only, with no record data."
                    ],
                    status=500,
                )
            )
        self.metrics.record_request(method, response[0], time.monotonic() - started)
        return response

    def _metrics(self) -> tuple[int, str, bytes, dict[str, str]]:
        """Operator counters in Prometheus text format; no record data."""
        try:
            version = self.store.conn.execute("PRAGMA user_version").fetchone()[0]
            database_up, schema_version = True, int(version)
        except Exception:
            database_up, schema_version = False, None
        body = self.metrics.render(database_up, schema_version).encode()
        return (200, "text/plain; version=0.0.4; charset=utf-8", body, {})

    def _handle(
        self,
        method: str,
        raw_path: str,
        form: dict[str, Any] | None = None,
        files: dict[str, tuple[str, bytes]] | None = None,
        headers: dict[str, Any] | None = None,
    ) -> tuple[int, str, bytes, dict[str, str]]:
        authority = target_authority_problem(raw_path, self._normalized_headers(headers).get("host", ""))
        if authority:
            return self._inject_csrf(error_page([f"request rejected: {authority}"], status=403))
        if method == "GET" and headers is not None:
            problem = self._foreign_host_problem(headers)
            if problem:
                return self._inject_csrf(error_page([f"request rejected: {problem}"], status=403))
        if method == "POST":
            problem = self._check_post_security(form or {}, headers)
            if problem:
                response = error_page([f"request rejected: {problem}"], status=403)
                if problem.startswith("missing or wrong CSRF token"):
                    # The foreign Host/Origin/Referer checks run
                    # before the token check, so reaching the token
                    # refusal means this is the engineer's own
                    # same-site form — left open across a restart,
                    # its token is stale. Hand the typed entry back
                    # with the fresh token instead of dropping it.
                    # A foreign send never reaches this branch.
                    path = urlparse(raw_path).path.rstrip("/") or "/"
                    response = with_retry_form(response, path, form or {}, files or {}, statuses=(403,))
                return self._inject_csrf(response)
            duplicate_errors = self._duplicate_field_errors(form or {}) or self._unreadable_day_errors(form)
            if duplicate_errors:
                # Same-site send (the foreign checks above passed):
                # hand the typed entry back like every other
                # refusal, the conflicting values as an unselected
                # choice, instead of dropping the whole entry.
                parsed_dup = urlparse(raw_path)
                dup_path = parsed_dup.path.rstrip("/") or "/"
                if parsed_dup.query:
                    dup_path = f"{dup_path}?{parsed_dup.query}"
                response = with_retry_form(error_page(duplicate_errors), dup_path, form or {}, files or {})
                return self._inject_csrf(response)
        form = form or {}
        files = files or {}
        parsed = urlparse(raw_path)
        path = parsed.path.rstrip("/") or "/"
        raw_query = self._dashed_days(parse_qs(parsed.query, keep_blank_values=True))
        duplicate_errors = self._duplicate_field_errors(raw_query, kind="query") or self._unreadable_day_errors(
            raw_query
        )
        if duplicate_errors:
            return self._inject_csrf(error_page(duplicate_errors))
        query = {k: v[0] for k, v in raw_query.items()}
        routes = build_routes(self, form, files, query)
        for route_method, pattern, handler in routes:
            match = re.match(pattern, path)
            if match and route_method == method:
                oversized = self._oversized_route_id(match)
                if oversized is not None:
                    shown = oversized if len(oversized) <= 25 else oversized[:25] + "…"
                    return self._inject_csrf(
                        error_page(
                            [
                                f"not found: id {shown} "
                                f"is beyond the range a record id can carry, "
                                f"so no such record exists; nothing was saved"
                            ],
                            status=404,
                        )
                    )
                try:
                    response = handler(match)
                    if method == "POST":
                        response = with_retry_form(response, path, form, files)
                    return self._inject_csrf(response)
                except ValueError as exc:
                    # Archived-contract refusal: every
                    # surface answers the named 400, never a traceback.
                    if "contract is archived" not in str(exc):
                        raise
                    return self._inject_csrf(error_page([str(exc)]))
        return self._inject_csrf(error_page([f"not found: {path}"], status=404))
