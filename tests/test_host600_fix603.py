"""A foreign Host must be refused however the header name is cased,
and a malformed Content-Length must get a named 400, not a dropped
connection.  HTTP header names are case-insensitive, so checking only
the lowercase spelling lets a request that names a foreign host reach
the screen as if it were local."""

import socket
import threading
import unittest
from http.server import ThreadingHTTPServer

from claimward.__main__ import make_handler
from claimward.store import Store
from claimward.web import App


class RealHandlerHostTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(App(self.store)))
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.store.close()

    def raw(self, request: bytes) -> bytes:
        with socket.create_connection(("127.0.0.1", self.port), timeout=5) as sock:
            sock.sendall(request)
            chunks = []
            while True:
                chunk = sock.recv(65536)
                if not chunk:
                    break
                chunks.append(chunk)
        return b"".join(chunks)

    def get_with_host(self, header_name: str, host: str) -> bytes:
        return self.raw(f"GET / HTTP/1.1\r\n{header_name}: {host}\r\nConnection: close\r\n\r\n".encode())

    def test_foreign_host_refused_whatever_the_header_case(self):
        for header_name in ("host", "Host", "HOST", "hOsT"):
            with self.subTest(header_name=header_name):
                response = self.get_with_host(header_name, "evil603.example")
                self.assertTrue(
                    response.startswith(b"HTTP/1.0 403") or response.startswith(b"HTTP/1.1 403"), response[:200]
                )
                self.assertIn(b"evil603.example", response)

    def test_local_host_accepted_whatever_the_header_case(self):
        for header_name, host in (
            ("Host", f"127.0.0.1:{self.port}"),
            ("HOST", f"LOCALHOST:{self.port}"),
            ("hOsT", f"[::1]:{self.port}"),
        ):
            with self.subTest(header_name=header_name, host=host):
                response = self.get_with_host(header_name, host)
                self.assertTrue(
                    response.startswith(b"HTTP/1.0 200") or response.startswith(b"HTTP/1.1 200"), response[:200]
                )

    def test_malformed_content_length_named_400_not_dropped(self):
        for value in ("abc603", "-5"):
            with self.subTest(value=value):
                response = self.raw(
                    "POST /contracts HTTP/1.1\r\n"
                    f"Host: 127.0.0.1:{self.port}\r\n"
                    f"Content-Length: {value}\r\n"
                    "Connection: close\r\n\r\n".encode()
                )
                self.assertTrue(
                    response.startswith(b"HTTP/1.0 400") or response.startswith(b"HTTP/1.1 400"), response[:200]
                )
                self.assertIn(b"Content-Length", response)
                self.assertIn(value.encode(), response)
        self.assertEqual(self.store.list_contracts(), [])


if __name__ == "__main__":
    unittest.main()
