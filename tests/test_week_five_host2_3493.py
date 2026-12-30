"""Agreed five in one week: a Host header sent twice.

Hand calculation first (Decimal): week SPEC totals — materials
30 on site x200x60% = 3,600.00; diary labor 120/110, equipment
32/26; RFI blocks B; cost forecast 250,000, margin 50,000,
headroom 260,000; purchase 60x350 = 21,000, payable 12,250 due
2027-01-18.

A request that carries Host twice — foreign first and loopback
second, the reverse, or loopback twice — is not a local request
read two ways: HTTP (RFC 9112 section 3.2) says a server must
answer 400 to more than one Host field line. Reading whichever
value a header dict kept last lets the foreign name ride in
behind the loopback one. The same for Origin/Referer sent twice
with different values on a write. Every refusal names the
header and both values, and no total moves.
"""

import socket
import threading
from http.server import ThreadingHTTPServer

from claimward.__main__ import make_handler
from tests.test_week_five_csv_charset3371 import SPEC
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest


class WeekFiveHost2Test(WeekFivePdfNameTest):
    def raw(self, port: int, request: bytes) -> bytes:
        with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
            sock.sendall(request)
            chunks = []
            while True:
                chunk = sock.recv(65536)
                if not chunk:
                    break
                chunks.append(chunk)
        return b"".join(chunks)

    def test_duplicate_host_refused_named_totals_unchanged(self) -> None:
        cid = self.contract_week("عقد المحطة", "HST2", SPEC)
        totals = {
            "materials": ["3,600.00"],
            "site-diary": [">120<", ">110<", ">32<", ">26<"],
            "temporary-works?as_of=2027-01-07": ["Blocked BOQ items now: <strong class='num'>B</strong>"],
            "cash-flow-forecasts": ["250,000.00", "50,000.00", "260,000.00"],
            "purchase-orders": ["21,000.00", "12,250.00", "2027-01-18"],
        }
        for slug, needles in totals.items():
            html = self.get(f"/contracts/{cid}/{slug}")
            for needle in needles:
                self.assertIn(needle, html)

        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.app))
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            local = f"127.0.0.1:{port}"
            # One local Host still reaches the screen.
            ok = self.raw(
                port,
                f"GET /contracts/{cid}/materials HTTP/1.1\r\nHost: {local}\r\nConnection: close\r\n\r\n".encode(),
            )
            self.assertIn(b" 200 ", ok[:20], ok[:200])

            for first, second in (
                ("evil3493.example", local),
                (local, "evil3493.example"),
                (local, local),
            ):
                with self.subTest(first=first, second=second):
                    response = self.raw(
                        port,
                        (
                            f"GET /contracts/{cid}/materials HTTP/1.1\r\n"
                            f"Host: {first}\r\nHost: {second}\r\n"
                            "Connection: close\r\n\r\n"
                        ).encode(),
                    )
                    self.assertIn(b" 400 ", response[:20], response[:300])
                    self.assertIn(b"Host", response)
                    self.assertIn(first.encode(), response)
                    self.assertIn(second.encode(), response)

            # A write with Origin sent twice, foreign then local,
            # is refused by name and saves nothing.
            body = f"csrf_token={self.app.csrf_token}&name=forged3493"
            response = self.raw(
                port,
                (
                    "POST /contracts HTTP/1.1\r\n"
                    f"Host: {local}\r\n"
                    "Origin: http://evil3493.example\r\n"
                    f"Origin: http://{local}\r\n"
                    "Content-Type: application/x-www-form-urlencoded\r\n"
                    f"Content-Length: {len(body)}\r\n"
                    "Connection: close\r\n\r\n" + body
                ).encode(),
            )
            self.assertIn(b" 403 ", response[:20], response[:300])
            self.assertIn(b"evil3493.example", response)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

        # Case-variant duplicate names at the App door: the dict
        # keeps both spellings, so the check must not keep last.
        status, _, payload, _ = self.app.handle(
            "GET",
            f"/contracts/{cid}/materials",
            {},
            None,
            headers={"Host": "evil3493.example", "host": "127.0.0.1:8762"},
        )
        self.assertEqual(status, 403, payload.decode())
        self.assertIn("evil3493.example", payload.decode())

        names = [row["name"] for row in self.store.list_contracts()]
        self.assertNotIn("forged3493", names)
        for slug, needles in totals.items():
            html = self.get(f"/contracts/{cid}/{slug}")
            for needle in needles:
                self.assertIn(needle, html)
