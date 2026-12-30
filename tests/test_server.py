"""The real HTTP server on a real socket: home page serves, a foreign
Origin POST is rejected, and the threaded server can use SQLite."""

import http.client
import threading
import unittest
from http.server import ThreadingHTTPServer

from claimward.__main__ import make_handler
from claimward.store import Store
from claimward.web import App


class ServerTest(unittest.TestCase):
    def test_server_serves_and_rejects_foreign_origin(self):
        app = App(Store(":memory:"))
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(app))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            port = server.server_address[1]
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request("GET", "/")
            response = conn.getresponse()
            body = response.read().decode("utf-8")
            self.assertEqual(response.status, 200)
            self.assertIn("csrf_token", body)
            conn.request(
                "POST",
                "/contracts",
                body="name=x",
                headers={"Origin": "https://evil.example", "Content-Type": "application/x-www-form-urlencoded"},
            )
            response = conn.getresponse()
            response.read()
            self.assertEqual(response.status, 403)
            conn.close()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
