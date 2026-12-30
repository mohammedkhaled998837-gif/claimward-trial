"""Agreed five in one week: authority inside the request target.

Hand calculation first (Decimal): week SPEC totals — materials
30 on site x200x60% = 3,600.00; diary labor 120/110, equipment
32/26; RFI blocks B; cost forecast 250,000, margin 50,000,
headroom 260,000; purchase 60x350 = 21,000, payable 12,250 due
2027-01-18.

RFC 9112 section 3.2.2: in absolute-form (http://authority/path)
the target authority is the effective Host, and a mismatch with
the Host field line is a 400. A foreign authority riding behind
a loopback Host must be refused by name, a write must save
nothing, and the same loopback authority in absolute-form must
reach the screen like the ordinary path does.
"""

import socket
import threading
from http.server import ThreadingHTTPServer

from claimward.__main__ import make_handler
from tests.test_week_five_csv_charset3371 import SPEC
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest


class WeekFiveHost4Test(WeekFivePdfNameTest):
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

    def test_target_authority_must_match_host_totals_unchanged(self) -> None:
        cid = self.contract_week("عقد المحطة", "HST4", SPEC)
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
            # Absolute-form naming this same loopback authority
            # reaches the screen, query included.
            ok = self.raw(
                port,
                (
                    f"GET http://{local}/contracts/{cid}/materials HTTP/1.1\r\n"
                    f"Host: {local}\r\nConnection: close\r\n\r\n"
                ).encode(),
            )
            self.assertIn(b" 200 ", ok[:20], ok[:300])
            self.assertIn(b"3,600.00", ok)

            for label, target in (
                ("foreign authority", f"http://evil3534.example/contracts/{cid}/materials"),
                ("mismatched loopback port", f"http://127.0.0.1:9/contracts/{cid}/materials"),
                ("userinfo authority", f"http://{local}@evil3534.example/contracts/{cid}/materials"),
                ("https absolute-form", f"https://{local}/contracts/{cid}/materials"),
            ):
                with self.subTest(label=label):
                    response = self.raw(
                        port,
                        (f"GET {target} HTTP/1.1\r\nHost: {local}\r\nConnection: close\r\n\r\n").encode(),
                    )
                    self.assertIn(b" 400 ", response[:20], response[:300])
                    self.assertIn(b"authority", response.lower())

            # A foreign-authority write saves nothing, token or not.
            body = f"csrf_token={self.app.csrf_token}&name=forged3534"
            response = self.raw(
                port,
                (
                    "POST http://evil3534.example/contracts HTTP/1.1\r\n"
                    f"Host: {local}\r\n"
                    "Content-Type: application/x-www-form-urlencoded\r\n"
                    f"Content-Length: {len(body)}\r\n"
                    "Connection: close\r\n\r\n" + body
                ).encode(),
            )
            self.assertIn(b" 400 ", response[:20], response[:300])
            self.assertIn(b"authority", response.lower())
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

        # Same rule at the App door when headers are supplied.
        status, _, payload, _ = self.app.handle(
            "GET",
            f"http://127.0.0.1:8762/contracts/{cid}/materials",
            {},
            None,
            headers={"Host": "127.0.0.1:8762"},
        )
        self.assertEqual(status, 200, payload.decode()[:300])
        self.assertIn("3,600.00", payload.decode())
        status, _, payload, _ = self.app.handle(
            "GET",
            f"http://evil3534.example/contracts/{cid}/materials",
            {},
            None,
            headers={"Host": "127.0.0.1:8762"},
        )
        self.assertEqual(status, 403, payload.decode()[:300])
        self.assertIn("authority", payload.decode().lower())
        # Network-path form at the App door (the stdlib handler
        # collapses a leading // before dispatch, so over the
        # socket it is an ordinary unknown path, never a screen).
        status, _, payload, _ = self.app.handle(
            "GET",
            f"//evil3534.example/contracts/{cid}/materials",
            {},
            None,
            headers={"Host": "127.0.0.1:8762"},
        )
        self.assertEqual(status, 403, payload.decode()[:300])
        self.assertIn("authority", payload.decode().lower())

        names = [row["name"] for row in self.store.list_contracts()]
        self.assertNotIn("forged3534", names)
        for slug, needles in totals.items():
            html = self.get(f"/contracts/{cid}/{slug}")
            for needle in needles:
                self.assertIn(needle, html)
