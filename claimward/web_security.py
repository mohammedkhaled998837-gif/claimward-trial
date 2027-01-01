"""Request security and liveness for the composed App.

Foreign Origin/Host and CSRF checks, duplicate-field refusal,
oversized route ids, and the health answer.  Mixed into App; the
store and CSRF token are owned by App.__init__.
"""

from __future__ import annotations

import hmac
import json
import re
from typing import Any
from urllib.parse import urlparse

from .pages.common import _first

# A field that holds a date, by the last words of its name.
_DAY_FIELD = re.compile(
    r"(^|_)(date|on|day|from|to|until|since|as_of|start|end|deadline|due|submitted|certified|paid|issued|expiry"
    r"|applied|requested|given)(_|$)"
)
_EIGHT_DIGIT_DAY = re.compile(r"[12][0-9]{3}(0[1-9]|1[0-2])(0[1-9]|[12][0-9]|3[01])")
_UNDASHED_DAY = re.compile(_EIGHT_DIGIT_DAY.pattern + r"|[0-9]{4}-?W[0-9]{2}(-?[1-7])?")


def target_authority_problem(raw_path: str, host: str) -> str | None:
    """Name an authority inside the request target itself.

    In absolute-form (http://authority/path) the target authority
    is the effective Host (RFC 9112 section 3.2.2), and routing
    reads only the path — so a foreign authority riding behind a
    loopback Host would reach the screen as a local request.
    The authority must be exactly the Host value over plain http;
    anything else (foreign, mismatched port, userinfo, https, a
    network-path //authority) is refused by name. An ordinary
    origin-form target carries no authority and passes.
    """
    parsed = urlparse(raw_path)
    if not parsed.netloc and not parsed.scheme:
        return None
    if parsed.scheme not in ("", "http") or parsed.netloc.lower() != host.strip().lower():
        shown = f"{parsed.scheme}://{parsed.netloc}" if parsed.scheme else f"//{parsed.netloc}"
        return (
            f"request-target authority ({shown}) does not match the "
            "Host header; send the ordinary path on this local "
            "address; nothing was saved"
        )
    return None


class WebSecurityMixin:
    store: Any
    csrf_token: str

    def _csrf_field(self) -> str:
        return f"<input type='hidden' name='csrf_token' value='{self.csrf_token}'>"

    def _inject_csrf(self, response: tuple[int, str, bytes, dict[str, str]]) -> tuple[int, str, bytes, dict[str, str]]:
        """Put the token in POST forms only, never in a GET form.

        A GET form submits into the page address, so a token there
        would show in the URL and stay in the browser history; the
        search box must not carry it.  A form with no method is a
        GET form in HTML, so it gets no token either.
        """
        status, content_type, payload, headers = response
        if "text/html" in content_type and payload:
            text = payload.decode("utf-8")

            def inject(match: re.Match[str]) -> str:
                tag = match.group(1)
                method = re.search(r"\bmethod\s*=\s*(?:'([^']*)'|\"([^\"]*)\"|([^\s>]+))", tag, re.IGNORECASE)
                value = next((g for g in method.groups() if g is not None), "") if method else ""
                if value.lower() != "post":
                    return tag
                return tag + self._csrf_field()

            text = re.sub(
                r"(<form\b[^>]*>)(?!<input type='hidden' name='csrf_token')",
                inject,
                text,
            )
            payload = text.encode("utf-8")
        return status, content_type, payload, headers

    @staticmethod
    def _normalized_headers(headers: dict[str, Any] | None) -> dict[str, str]:
        """Header names are case-insensitive: Host, HOST and host are
        the same header, so every check reads them lowercased."""
        return {str(k).lower(): str(v) for k, v in (headers or {}).items()}

    @staticmethod
    def _duplicate_header_problem(
        headers: dict[str, Any] | None, name: str, *, identical_too: bool = False
    ) -> str | None:
        """Name a header sent more than once under any casing.

        A dict keeps both spellings of Host/host, so normalizing
        by lowercasing alone silently keeps whichever value came
        last and lets a foreign name ride in behind a loopback
        one. Host is refused duplicated even identically (RFC
        9112 section 3.2: more than one Host field line is a
        400); Origin/Referer are refused when the repeats
        disagree, an identical repeat being unambiguous.
        """
        values = [str(v).strip() for k, v in (headers or {}).items() if str(k).lower() == name]
        if len(values) < 2 or (not identical_too and len(set(values)) < 2):
            return None
        shown = ", ".join(repr(value[:80]) for value in values)
        return f"duplicate {name.capitalize()} header ({shown}): send it once; nothing was saved"

    @classmethod
    def _foreign_host_problem(cls, headers: dict[str, Any] | None) -> str | None:
        """Name a foreign Host, however its header name was cased.

        The whole value must be a loopback name with an optional
        numeric port: a malformed Host that merely starts with a
        loopback name ("[::1]evil.example",
        "127.0.0.1:8762@evil.example") is not a loopback Host.
        """
        duplicate = cls._duplicate_header_problem(headers, "host", identical_too=True)
        if duplicate:
            return duplicate
        if headers is None:
            # Internal call without a request: no Host to judge.
            return None
        host = cls._normalized_headers(headers).get("host", "").strip()
        if not host:
            # HTTP/1.1 requires exactly one Host field line (RFC
            # 9112 section 3.2); a request without one, or with an
            # empty one, is not a local request read generously.
            return "missing or empty Host header: send exactly one Host; nothing was saved"
        match = re.fullmatch(r"(127\.0\.0\.1|localhost|\[::1\])(?::(\d+))?", host, re.IGNORECASE)
        if not match or (match.group(2) is not None and not 1 <= int(match.group(2)) <= 65535):
            return f"foreign Host rejected: {host}"
        return None

    def _check_post_security(self, form: dict[str, Any], headers: dict[str, Any] | None) -> str | None:
        """Reject foreign Origin/Host and missing/wrong CSRF token.

        Another site open in the browser must not be able to POST to
        this local screen: a forged cross-site POST must never
        change a claim, a payment, or any money figure.
        """
        problem = self._foreign_host_problem(headers)
        if problem:
            return problem
        for name in ("origin", "referer"):
            duplicate = self._duplicate_header_problem(headers, name)
            if duplicate:
                return duplicate
        headers = self._normalized_headers(headers)
        host = headers.get("host", "")
        # This screen is served over plain http on loopback, so the only
        # same-site Origin/Referer is http://<host>. An https Origin for
        # the same host, or any foreign Referer, is another site.
        for name in ("origin", "referer"):
            value = headers.get(name, "")
            if not value:
                continue
            parsed = urlparse(value)
            if (
                parsed.scheme != "http"
                or not host
                or parsed.netloc.lower() != host.lower()
                or parsed.username
                or parsed.password
            ):
                return f"foreign {name.capitalize()} rejected: {value}"
        token = _first(form, "csrf_token")
        if not token or not hmac.compare_digest(token, self.csrf_token):
            return "missing or wrong CSRF token — reload the page and retry"
        return None

    @staticmethod
    def _duplicate_field_errors(form: dict[str, Any] | None, kind: str = "field") -> list[str]:
        """Every screen field and every query parameter is
        single-valued, so one sent more than once with different
        values is ambiguous: refuse naming each such field or
        parameter and its conflicting values instead of silently
        keeping the first and discarding the rest.  A repeat
        carrying the identical value is unambiguous."""
        english = "query parameter" if kind == "query" else "field"
        errors: list[str] = []
        for name, values in (form or {}).items():
            if not isinstance(values, list) or len(values) < 2:
                continue
            distinct: list[Any] = []
            for value in values:
                if value not in distinct:
                    distinct.append(value)
            if len(distinct) > 1:
                shown = ", ".join(repr(str(value)[:60]) for value in distinct)
                errors.append(
                    f"{english} {name} was sent more than "
                    f"once with different values ({shown}); send it "
                    f"once with the one value meant; nothing was saved"
                )
        return errors

    @staticmethod
    def _dashed_days(query: dict[str, list[str]]) -> dict[str, list[str]]:
        """The day in an address is only read, so 20260302 becomes 2026-03-02."""
        return {
            name: [
                f"{v[:4]}-{v[4:6]}-{v[6:]}" if _DAY_FIELD.search(name) and _EIGHT_DIGIT_DAY.fullmatch(v) else v
                for v in values
            ]
            for name, values in query.items()
        }

    @staticmethod
    def _unreadable_day_errors(form: dict[str, Any] | None) -> list[str]:
        """Date fields typed without dashes, such as 20260302.

        Newer Python versions read that as a date, but the records are
        compared as YYYY-MM-DD text, so a payment saved that way would fall
        out of every report up to a day."""
        errors: list[str] = []
        for name, values in (form or {}).items():
            if not _DAY_FIELD.search(name):
                continue
            for value in values if isinstance(values, list) else [values]:
                typed = str(value).strip()
                if _UNDASHED_DAY.fullmatch(typed):
                    errors.append(f"{name} {typed!r} is not a date; type it as YYYY-MM-DD; nothing was saved")
        return errors

    # -- routing -------------------------------------------------------------
    @staticmethod
    def _oversized_route_id(match: re.Match[str]) -> str | None:
        """The first captured id too large for a record to carry.

        Record ids are SQLite integers (signed 64-bit), so an id in
        the address beyond that range names no record that could
        exist: answer the named not-found instead of handing SQLite
        a value it rejects with an unhandled OverflowError (a 500
        or a dropped connection).  Compared as text so an absurdly
        long digit string is refused without converting it.
        """
        for group in match.groups():
            if not group or not group.isdigit():
                continue
            digits = group.lstrip("0") or "0"
            if len(digits) > 19 or (len(digits) == 19 and digits > "9223372036854775807"):
                return group
        return None

    def _health(self) -> tuple[int, str, bytes, dict[str, str]]:
        """Liveness for the operator/container healthcheck: the process
        answers and its database answers a trivial query.  No record
        data is exposed."""
        try:
            self.store.conn.execute("SELECT 1").fetchone()
        except Exception:
            body = json.dumps({"status": "error", "database": "unreachable"}).encode()
            return (503, "application/json", body, {})
        body = json.dumps({"status": "ok", "database": "ok"}).encode()
        return (200, "application/json", body, {})
