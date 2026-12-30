"""A client that goes away mid-request is not a server error.

Closing the socket while the body is still arriving used to print a
BrokenPipeError / ConnectionResetError traceback on the server's
stderr when the handler answered the closed client, and a partial
body could be acted on as if it were whole -- a contract form whose
declared length never fully arrived still created the contract.
The disconnect is now handled quietly by name, an incomplete body
is refused by name with nothing saved, and the screen keeps
answering.
"""

import contextlib
import io
import socket
import struct
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from urllib.parse import urlencode

import claimward.__main__ as main_module
from claimward.__main__ import make_handler
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ClientDisconnectQuietTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        # The server class the program itself runs.
        server_class = getattr(main_module, "QuietDisconnectServer", ThreadingHTTPServer)
        self.server = server_class(("127.0.0.1", 0), make_handler(self.app))
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.store.close()

    def contract_body(self) -> bytes:
        form = {name: values[0] for name, values in CONTRACT_FORM.items()}
        form["csrf_token"] = self.app.csrf_token
        return urlencode(form).encode()

    def post_headers(self, declared_length: int) -> bytes:
        return (
            "POST /contracts HTTP/1.1\r\n"
            f"Host: 127.0.0.1:{self.port}\r\n"
            "Content-Type: application/x-www-form-urlencoded\r\n"
            f"Content-Length: {declared_length}\r\n"
            "Connection: close\r\n\r\n"
        ).encode()

    def rst_close(self, sock: socket.socket) -> None:
        # Close with RST, like a browser tab killed mid-upload,
        # instead of a polite FIN the reply might still slip past.
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        sock.close()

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

    def test_held_body_socket_closed_mid_read_is_quiet(self):
        body = self.contract_body()
        captured = io.StringIO()
        with contextlib.redirect_stderr(captured):
            sock = socket.create_connection(("127.0.0.1", self.port), timeout=5)
            sock.sendall(self.post_headers(len(body) + 500) + body)
            self.rst_close(sock)
            # A second client that vanishes mid-request-line.
            sock = socket.create_connection(("127.0.0.1", self.port), timeout=5)
            sock.sendall(b"GET /con")
            self.rst_close(sock)
            time.sleep(0.8)
            response = self.raw(f"GET / HTTP/1.1\r\nHost: 127.0.0.1:{self.port}\r\nConnection: close\r\n\r\n".encode())
            self.assertIn(b" 200 ", response.split(b"\r\n", 1)[0])
        noise = captured.getvalue()
        self.assertNotIn("Traceback", noise)
        self.assertNotIn("BrokenPipeError", noise)
        self.assertNotIn("ConnectionResetError", noise)
        self.assertEqual(self.store.list_contracts(), [])
        # A well-formed post still works afterwards.
        response = self.raw(self.post_headers(len(body)) + body)
        self.assertIn(b" 303 ", response.split(b"\r\n", 1)[0])
        self.assertEqual(len(self.store.list_contracts()), 1)

    def test_incomplete_body_refused_by_name_nothing_saved(self):
        # Polite half-close after a whole form but short of the
        # declared length: the refusal still reaches the client,
        # names the shortfall, and the partial submission is not
        # acted on.
        body = self.contract_body()
        sock = socket.create_connection(("127.0.0.1", self.port), timeout=5)
        self.addCleanup(sock.close)
        sock.sendall(self.post_headers(len(body) + 500) + body)
        sock.shutdown(socket.SHUT_WR)
        chunks = []
        while True:
            chunk = sock.recv(65536)
            if not chunk:
                break
            chunks.append(chunk)
        text = b"".join(chunks).decode("utf-8", "replace")
        self.assertIn(" 400 ", text.split("\r\n", 1)[0])
        self.assertIn("incomplete", text)
        self.assertIn("nothing was saved", text)
        self.assertEqual(self.store.list_contracts(), [])


if __name__ == "__main__":
    unittest.main()
