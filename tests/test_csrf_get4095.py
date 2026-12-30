"""csrf_token never rides in a GET form (2026-12-30 04:14).

A GET form puts its fields in the page address, so a token hidden
in the search box lands in the URL and the browser history after
every search.  The token belongs to POST forms only: _inject_csrf
injects there and nowhere else, search_box carries no hidden
token, and a POST without the token is still refused.
"""

import re
import unittest
from urllib.parse import urlencode

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

FORM = re.compile(r"<form\b([^>]*)>(.*?)</form>", re.S)
FIELD = re.compile(r"<(?:input|select|textarea)\b[^>]*\bname='([^']*)'[^>]*>")


def forms(html):
    """(method, action, field names, whole form html) per form."""
    out = []
    for attrs, body in FORM.findall(html):
        method = re.search(r"method='([^']*)'", attrs)
        action = re.search(r"action='([^']*)'", attrs)
        out.append(
            (
                (method.group(1) if method else "get").lower(),
                action.group(1) if action else "",
                FIELD.findall(body),
                body,
            )
        )
    return out


class CsrfGet4095Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        self.token = self.app.csrf_token
        status, _, _, headers = self.app.handle("POST", "/contracts", dict(CONTRACT_FORM, csrf_token=[self.token]))
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self):
        self.store.close()

    def get(self, path):
        status, _, payload, _ = self.app.handle("GET", path)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_no_get_form_carries_csrf_and_search_url_is_clean(self):
        pages = [
            "/",
            "/portfolio",
            "/report",
            f"/contracts/{self.cid}",
            f"/contracts/{self.cid}/materials",
            f"/contracts/{self.cid}/site-diary",
            f"/contracts/{self.cid}/purchase-orders",
            f"/contracts/{self.cid}/aging",
            f"/contracts/{self.cid}/next-claim-forecast",
        ]
        get_forms = 0
        search_forms = 0
        for path in pages:
            for method, action, names, body in forms(self.get(path)):
                if method != "get":
                    continue
                get_forms += 1
                self.assertNotIn("csrf_token", names, f"{path} GET {action}")
                self.assertNotIn(self.token, body, f"{path} GET {action}")
                if "q" in names:
                    search_forms += 1
                    # What the browser puts in the address on submit.
                    query = urlencode([(name, "x") for name in names])
                    self.assertNotIn("csrf_token", query, f"{path} search URL")
                    self.assertNotIn(self.token, query, f"{path} search URL")
        # The crawl really saw GET forms and search boxes, not none.
        self.assertGreaterEqual(get_forms, 5)
        self.assertGreaterEqual(search_forms, 2)

    def test_post_forms_still_carry_token_and_refuse_without_it(self):
        for path in ("/", f"/contracts/{self.cid}", f"/contracts/{self.cid}/materials"):
            post_forms = [f for f in forms(self.get(path)) if f[0] == "post"]
            self.assertTrue(post_forms, path)
            for _method, action, names, body in post_forms:
                self.assertIn("csrf_token", names, f"{path} POST {action}")
                self.assertIn(self.token, body, f"{path} POST {action}")
        # Without the token: refused, nothing created.
        before = len(self.store.list_contracts())
        status, _, payload, _ = self.app.handle("POST", "/contracts", CONTRACT_FORM)
        self.assertEqual(status, 403, payload.decode())
        self.assertEqual(len(self.store.list_contracts()), before)
        # With it: accepted.
        form = dict(CONTRACT_FORM, csrf_token=[self.token])
        form["name"] = ["عقد تاني لاختبار الرمز"]
        status, *_ = self.app.handle("POST", "/contracts", form)
        self.assertEqual(status, 303)
        self.assertEqual(len(self.store.list_contracts()), before + 1)


if __name__ == "__main__":
    unittest.main()
