"""Six import/form bugs: minor cases in different files.

1. A CSV refused for encoding must not claim ``delimiter: xlsx``.
2. A foreign Referer, or an https Origin for this http local screen,
   is rejected even with a valid CSRF token.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


def text(response):
    return response[2].decode("utf-8")


class SixBugMinorsTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        self.token = self.app.csrf_token

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None, headers=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.token])
        return self.app.handle("POST", path, form, files, headers=headers)

    def create_contract(self):
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        return int(headers["Location"].rsplit("/", 1)[1])

    def test_csv_encoding_refusal_does_not_say_delimiter_xlsx(self):
        contract_id = self.create_contract()
        data = ("code,description,unit,qty,rate\nA,حفر عميق,m3,10,100\n").encode("cp1256")
        preview = text(
            self.post(
                f"/contracts/{contract_id}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", data)}
            )
        )
        self.assertIn("0 imported", preview)
        self.assertNotIn("delimiter: <code>xlsx</code>", preview)
        self.assertIn("not read", preview)
        self.assertEqual(self.store.list_items(contract_id), [])

    def test_measurement_check_csv_refusal_does_not_say_xlsx(self):
        contract_id = self.create_contract()
        data = ("code,current_qty,location,date\nA,10,محور,2027-01-28\n").encode("cp1256")
        page = text(
            self.post(
                f"/contracts/{contract_id}/check-measurements",
                {"encoding": ["utf-8"]},
                files={"measurements_file": ("m.csv", data)},
            )
        )
        self.assertIn("0 imported", page)
        self.assertNotIn("delimiter:\n<code>xlsx</code>", page)
        self.assertIn("not read", page)

    def test_foreign_referer_and_https_origin_rejected(self):
        form = dict(CONTRACT_FORM, csrf_token=[self.token])
        for headers in (
            {"Host": "127.0.0.1:8762", "Referer": "https://evil.example/page"},
            {"Host": "127.0.0.1:8762", "Origin": "https://127.0.0.1:8762"},
            {"Host": "127.0.0.1:8762", "Referer": "https://127.0.0.1:8762/contracts"},
        ):
            status, *_ = self.app.handle("POST", "/contracts", form, headers=headers)
            self.assertEqual(status, 403, headers)
            self.assertEqual(self.store.list_contracts(), [])
        # Same http origin/referer with token still works.
        status, *_ = self.app.handle(
            "POST",
            "/contracts",
            form,
            headers={"Host": "127.0.0.1:8762", "Origin": "http://127.0.0.1:8762", "Referer": "http://127.0.0.1:8762/"},
        )
        self.assertEqual(status, 303)
        self.assertEqual(len(self.store.list_contracts()), 1)


if __name__ == "__main__":
    unittest.main()
