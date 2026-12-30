"""Run Claimward locally:  python -m claimward

Environment:
  CLAIMWARD_PORT  port to listen on (default 8762)
  CLAIMWARD_HOST  interface to bind (default 127.0.0.1)
  CLAIMWARD_DB    SQLite database path (default ./claimward.db)
"""

from __future__ import annotations

import os
import re
import socket
import sqlite3
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import structlog

from .store import Store
from .web import App, parse_body
from .web_security import target_authority_problem

# Structured JSON logs for the operator: startup and one line per
# request (method, path without query, status).  Form contents and
# record names are never logged.
structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ]
)
log = structlog.get_logger("claimward")

# Largest request body read into memory.  A BOQ or measurement file
# is far below this; a declared length past it is refused by name
# before a single byte is read, so an absurd Content-Length can
# neither allocate its claim nor block a handler thread waiting for
# bytes that never arrive.
MAX_BODY_BYTES = 20 * 1024 * 1024


class QuietDisconnectServer(ThreadingHTTPServer):
    def handle_error(
        self,
        request: socket.socket | tuple[bytes, socket.socket],
        client_address: Any,
    ) -> None:
        # A client that disconnects before its request line has
        # even arrived is not a server error; name it in one
        # quiet line instead of socketserver's full traceback.
        # Anything else keeps the default traceback.
        if isinstance(sys.exc_info()[1], ConnectionError):
            print(
                "Claimward: a client disconnected before its request finished; that request ended there.",
                file=sys.stderr,
            )
            return
        super().handle_error(request, client_address)


def make_handler(app: App) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def _plain_refusal(self, status: int, payload: bytes) -> None:
            # The declared body stays unread, so this connection
            # cannot carry a next request.
            self.close_connection = True
            self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(payload)

        def _dispatch(self, method: str) -> None:
            # A header dict keeps only the last of a repeated field
            # line, so Host sent twice (foreign, then loopback)
            # would read as local. Refuse a duplicated Host by
            # name before anything is read (RFC 9112 section 3.2),
            # and Origin/Referer repeated with different values.
            grouped: dict[str, list[str]] = {}
            for name, value in self.headers.items():
                grouped.setdefault(name.lower(), []).append(value.strip())
            for name in ("host", "origin", "referer"):
                values = grouped.get(name, [])
                if len(values) > 1 and (name == "host" or len(set(values)) > 1):
                    shown = ", ".join(repr(value[:80]) for value in values)
                    payload = (
                        f"ترويسة {name.capitalize()} وصلت أكتر من مرة ({shown}) — "
                        f"duplicate {name.capitalize()} header ({shown}): send it "
                        "once; nothing was saved"
                    ).encode()
                    self._plain_refusal(400 if name == "host" else 403, payload)
                    return
            # HTTP/1.1 requires exactly one Host field line (RFC
            # 9112 section 3.2): missing, empty, or a loopback name
            # with an impossible port is a named 400, never a local
            # request read generously.
            host_values = grouped.get("host", [])
            host = host_values[0] if host_values else ""
            port_match = re.fullmatch(r"(?:127\.0\.0\.1|localhost|\[::1\])(?::(\d+))?", host, re.IGNORECASE)
            loopbackish = re.fullmatch(r"(?:127\.0\.0\.1|localhost|\[::1\])(?::.*)?", host, re.IGNORECASE)
            if not host or (
                loopbackish
                and (not port_match or (port_match.group(1) is not None and not 1 <= int(port_match.group(1)) <= 65535))
            ):
                payload = (
                    f"ترويسة Host ناقصة أو غير صالحة ({host!r}) — "
                    f"missing or invalid Host header ({host!r}): send "
                    "exactly one Host with a port from 1 to 65535; "
                    "nothing was saved"
                ).encode()
                self._plain_refusal(400, payload)
                return
            # An authority inside the target itself (absolute-form
            # or //authority) is the effective Host (RFC 9112
            # section 3.2.2): a foreign one behind a loopback Host
            # is a named 400 before the body is read, never a
            # local request routed by its path alone.
            authority = target_authority_problem(self.path, host)
            if authority:
                self._plain_refusal(400, authority.encode())
                return
            raw_length = self.headers.get("Content-Length")
            try:
                length = int(raw_length) if raw_length is not None else 0
                if length < 0:
                    raise ValueError
            except ValueError:
                # A malformed length is a named refusal, never a
                # silently dropped connection.
                payload = (
                    f"Content-Length غير صالح ({raw_length!r}) — "
                    f"invalid Content-Length {raw_length!r}: send a "
                    "non-negative whole number of bytes; "
                    "nothing was saved"
                ).encode()
                self._plain_refusal(400, payload)
                return
            if length > MAX_BODY_BYTES:
                payload = (
                    f"حجم الطلب أكبر من الحد ({length} بايت، الحد "
                    f"{MAX_BODY_BYTES} بايت) — request body too "
                    f"large: {length} bytes declared, the limit is "
                    f"{MAX_BODY_BYTES} bytes; split the file or "
                    "remove what is not needed, then send it again; "
                    "nothing was saved"
                ).encode()
                self._plain_refusal(413, payload)
                return
            body = self.rfile.read(length) if length else b""
            if len(body) < length:
                # The connection ended before the declared body
                # arrived.  Acting on the partial body could save
                # half a submission, so refuse it by name instead;
                # if the client is already gone the refusal send
                # ends quietly in do_GET/do_POST.
                payload = (
                    f"الطلب وصل ناقص ({len(body)} من {length} بايت) — "
                    f"request arrived incomplete ({len(body)} of "
                    f"{length} bytes), so nothing was saved; "
                    "send the form again"
                ).encode()
                self._plain_refusal(400, payload)
                return
            try:
                form, files = parse_body(self.headers.get("Content-Type", ""), body)
            except ValueError as exc:
                payload = str(exc).encode("utf-8")
                self.send_response(400)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                return
            status, content_type, payload, headers = app.handle(
                method, self.path, form, files, headers=dict(self.headers.items())
            )
            log.info("request", method=method, path=self.path.split("?", 1)[0], status=status)
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            for name, value in headers.items():
                self.send_header(name, value)
            self.end_headers()
            if payload:
                self.wfile.write(payload)

        def do_GET(self) -> None:
            self._serve("GET")

        def do_POST(self) -> None:
            self._serve("POST")

        def _serve(self, method: str) -> None:
            try:
                self._dispatch(method)
            except ConnectionError:
                # The client went away mid-body or mid-reply (tab
                # closed, upload abandoned).  That is the client's
                # choice, not a server error: end this connection
                # quietly instead of printing a BrokenPipeError /
                # ConnectionResetError traceback.  A body that
                # never fully arrived was never parsed or saved.
                self.close_connection = True

        def log_message(self, format: str, *args: object) -> None:
            pass

    return Handler


USAGE = """Usage: claimward [--help] [--version]

Run Claimward, the contractor's monthly payment-claim program, then
open http://127.0.0.1:8762 in a browser.  With no argument the server
starts; --help prints this text and --version prints the version,
without starting anything.

Environment:
  CLAIMWARD_PORT  port to listen on (default 8762)
  CLAIMWARD_HOST  interface to bind (default 127.0.0.1)
  CLAIMWARD_DB    SQLite database path (default ./claimward.db)
"""


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    if args in (["--help"], ["-h"]):
        print(USAGE, end="")
        raise SystemExit(0)
    if args == ["--version"]:
        from . import __version__

        print(f"claimward {__version__}")
        raise SystemExit(0)
    if args:
        print(
            f"claimward: unknown argument {args[0]!r}; run 'claimward --help' for usage. Nothing was started.",
            file=sys.stderr,
        )
        raise SystemExit(2)
    raw_port = os.environ.get("CLAIMWARD_PORT", "8762")
    try:
        port = int(raw_port)
    except ValueError:
        port = -1
    if not 0 <= port <= 65535:
        # A mistyped port must be refused by name before anything
        # starts: int() alone tracebacks on text, and an out-of-range
        # number silently wraps to a different port while the log
        # still prints the typed one, so the printed address is dead.
        print(
            f"claimward: CLAIMWARD_PORT {raw_port!r} is not a port number "
            "from 0 to 65535; nothing was started. "
            "Fix CLAIMWARD_PORT or unset it for the default 8762.",
            file=sys.stderr,
        )
        raise SystemExit(2) from None
    host = os.environ.get("CLAIMWARD_HOST", "127.0.0.1")
    db_path = os.environ.get("CLAIMWARD_DB", "claimward.db")
    try:
        # Bind before opening the store: a bad CLAIMWARD_HOST or a
        # port already in use (a second instance) must be refused
        # by name, not traceback, and the database file must not be
        # created or migrated by a start that never serves.
        sock = socket.create_server((host, port))
    except OSError as exc:
        print(
            f"claimward: cannot listen on {host}:{port} ({exc}); "
            "nothing was started and no database was opened. "
            "Check CLAIMWARD_HOST and CLAIMWARD_PORT, or stop the "
            "program already using that port, then try again.",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
    try:
        store = Store(db_path)
    except sqlite3.OperationalError as exc:
        # The path cannot be opened at all (a directory, no
        # permission): name the path, do not call the file corrupt.
        print(
            f"Claimward cannot start: cannot open the database file "
            f"at {db_path} ({exc}). Check that CLAIMWARD_DB points "
            "at a file the program can read and write and that the "
            "disk has room, then try again.",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
    except sqlite3.DatabaseError as exc:
        # A corrupt or foreign file is a named refusal with the way
        # back, never a traceback.  Store has already closed the
        # connection, so the file can be renamed aside.
        print(
            "Claimward cannot start: the database file is corrupt or "
            f"not a Claimward database ({exc}); nothing was changed. "
            "Set the file aside and restore a backup copy, then try "
            "again.",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
    except ValueError as exc:
        # For example a database from a newer release: refused by
        # name, connection already closed by Store.
        print(f"Claimward cannot start: {exc}", file=sys.stderr)
        raise SystemExit(1) from None
    app = App(store)
    server = QuietDisconnectServer((host, port), make_handler(app), bind_and_activate=False)
    server.socket = sock
    server.server_address = sock.getsockname()
    server.server_activate()
    port = int(server.server_address[1])
    log.info("listening", host=host, port=port, database=db_path)
    print(f"Claimward listening on http://{host}:{port}  (database: {db_path})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
