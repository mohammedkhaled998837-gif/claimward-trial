"""A declared body larger than the program accepts must be refused
by name (413) before any of it is read.

Reading an absurd Content-Length first either tries to allocate it
(MemoryError, dropped connection) or blocks the handler thread
waiting for bytes that never arrive.  The refusal must name the
limit, save nothing, and leave the server answering.
"""

import socket
import threading
import unittest
from http.server import ThreadingHTTPServer

from claimward.__main__ import make_handler
from claimward.store import Store
from claimward.web import App

LIMIT = 20 * 1024 * 1024


class BodyLengthCapTest(unittest.TestCase):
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

    def post_declaring(self, length: int) -> bytes:
        # No body bytes follow: the refusal must come from the
        # declared length alone, before reading.
        return self.raw(
            "POST /contracts HTTP/1.1\r\n"
            f"Host: 127.0.0.1:{self.port}\r\n"
            "Content-Type: application/x-www-form-urlencoded\r\n"
            f"Content-Length: {length}\r\n"
            "Connection: close\r\n\r\n".encode()
        )

    def test_absurd_declared_length_named_413_before_read(self):
        for length in (LIMIT + 1, 100_000_000, 99_999_999_999_999_999_999):
            with self.subTest(length=length):
                response = self.post_declaring(length)
                self.assertTrue(
                    response.startswith(b"HTTP/1.0 413") or response.startswith(b"HTTP/1.1 413"),
                    response[:200],
                )
                self.assertIn(str(LIMIT).encode(), response)
                self.assertIn(b"nothing was saved", response)
        self.assertEqual(self.store.list_contracts(), [])

    def test_server_still_answers_after_refusal(self):
        self.post_declaring(100_000_000)
        response = self.raw(f"GET / HTTP/1.1\r\nHost: 127.0.0.1:{self.port}\r\nConnection: close\r\n\r\n".encode())
        self.assertTrue(
            response.startswith(b"HTTP/1.0 200") or response.startswith(b"HTTP/1.1 200"),
            response[:200],
        )


if __name__ == "__main__":
    unittest.main()
