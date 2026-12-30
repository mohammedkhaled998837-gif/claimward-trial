"""Agreed five in one week: a request with no usable Host.

Hand calculation first (Decimal): week SPEC totals — materials
30 on site x200x60% = 3,600.00; diary labor 120/110, equipment
32/26; RFI blocks B; cost forecast 250,000, margin 50,000,
headroom 260,000; purchase 60x350 = 21,000, payable 12,250 due
2027-01-18.

HTTP/1.1 requires exactly one Host field line (RFC 9112 section
3.2): a request without one, with an empty one, or with a
loopback name carrying an impossible port (empty, 0, above
65535) is not a local request read generously — it is refused
by name with a 400, a write saves nothing, and no total moves.
One ordinary local Host still reaches the screen.
"""

import socket
import threading
from http.server import ThreadingHTTPServer

from claimward.__main__ import make_handler
from tests.test_week_five_csv_charset3371 import SPEC
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest


class WeekFiveHost3Test(WeekFivePdfNameTest):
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

    def test_missing_or_bad_port_host_refused_named_totals_unchanged(self) -> None:
        cid = self.contract_week("عقد المحطة", "HST3", SPEC)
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
            ok = self.raw(
                port,
                f"GET /contracts/{cid}/materials HTTP/1.1\r\nHost: {local}\r\nConnection: close\r\n\r\n".encode(),
            )
            self.assertIn(b" 200 ", ok[:20], ok[:200])

            for label, host_line in (
                ("missing", ""),
                ("empty", "Host:\r\n"),
                ("blank", "Host:   \r\n"),
                ("empty port", "Host: 127.0.0.1:\r\n"),
                ("zero port", "Host: 127.0.0.1:0\r\n"),
                ("impossible port", "Host: 127.0.0.1:99999\r\n"),
                ("localhost impossible port", "Host: localhost:65536\r\n"),
            ):
                with self.subTest(label=label):
                    response = self.raw(
                        port,
                        (f"GET /contracts/{cid}/materials HTTP/1.1\r\n{host_line}Connection: close\r\n\r\n").encode(),
                    )
                    self.assertIn(b" 400 ", response[:20], response[:300])
                    self.assertIn(b"Host", response)

            # A hostless write saves nothing, token or not.
            body = f"csrf_token={self.app.csrf_token}&name=forged3516"
            response = self.raw(
                port,
                (
                    "POST /contracts HTTP/1.1\r\n"
                    "Content-Type: application/x-www-form-urlencoded\r\n"
                    f"Content-Length: {len(body)}\r\n"
                    "Connection: close\r\n\r\n" + body
                ).encode(),
            )
            self.assertIn(b" 400 ", response[:20], response[:300])
            self.assertIn(b"Host", response)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

        # Same refusal at the App door when headers are supplied.
        for headers in ({}, {"Host": ""}, {"Host": "127.0.0.1:99999"}):
            with self.subTest(headers=headers):
                status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}/materials", {}, None, headers=headers)
                self.assertEqual(status, 403, payload.decode())
                self.assertIn("Host", payload.decode())

        names = [row["name"] for row in self.store.list_contracts()]
        self.assertNotIn("forged3516", names)
        for slug, needles in totals.items():
            html = self.get(f"/contracts/{cid}/{slug}")
            for needle in needles:
                self.assertIn(needle, html)
