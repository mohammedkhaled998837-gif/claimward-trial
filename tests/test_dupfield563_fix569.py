"""A form field sent twice with conflicting values must be refused
naming the field, never silently first-wins.

Creating a claim with current_<item>=["5", "999"] and
delay_days=["0", "569"] stored a claim from the first values and
threw the second away unnamed; a payment amount=["1000", "59500"]
recorded 1000; retention_release/is_final pairs likewise.  Every
screen field is single-valued, so a repeated field carrying two
different values is ambiguous input of the same class as a
duplicate BOQ header column: the POST is refused naming each such
field and its conflicting values, and nothing is saved.  A field
repeated with the identical value is unambiguous and still works.
The same applies to a multipart file field sent twice with
different files, or one name sent as both a field and a file.
"""

import unittest

from claimward.store import Store
from claimward.web import App, parse_body
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class DuplicateField563Fix569Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def claim_form(self, **overrides):
        form = {
            "period_from": ["2027-03-01"],
            "period_to": ["2027-03-31"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            "prepared_by": ["Sara Adel"],
            "consultant_name": ["Nile Consulting"],
            f"current_{self.ids['A']}": ["5"],
            f"current_{self.ids['B']}": ["0"],
            f"current_{self.ids['C']}": ["0"],
        }
        form.update(overrides)
        return form

    def test_conflicting_claim_fields_refused_nothing_saved(self):
        form = self.claim_form(
            **{
                f"current_{self.ids['A']}": ["5", "999"],
                "delay_days": ["0", "569"],
                "retention_release": ["0", "5690"],
                "is_final": ["no", "yes"],
            }
        )
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        for field in (f"current_{self.ids['A']}", "delay_days", "retention_release", "is_final"):
            self.assertIn(field, text)
        self.assertIn("999", text)
        self.assertIn("569", text)
        self.assertEqual(self.store.list_claims(self.cid), [])

    def test_conflicting_payment_amount_refused_nothing_saved(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/payments",
            {"reference": ["PAY569"], "date_paid": ["2027-04-15"], "amount": ["1000", "59500"]},
        )
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        self.assertIn("amount", text)
        self.assertIn("1000", text)
        self.assertIn("59500", text)
        self.assertEqual(self.store.list_payments(self.cid), [])

    def test_conflicting_csrf_token_refused(self):
        form = self.claim_form()
        form["csrf_token"] = [self.app.csrf_token, "569" * 21]
        status, _, payload, _ = self.app.handle("POST", f"/contracts/{self.cid}/claims", form, None)
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("csrf_token", payload.decode())
        self.assertEqual(self.store.list_claims(self.cid), [])

    def test_identical_repeat_is_unambiguous_and_works(self):
        form = self.claim_form(delay_days=["0", "0"], is_final=["no", "no"])
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_claims(self.cid)), 1)

    def test_duplicate_file_field_refused_naming_it(self):
        body = (
            b"--BOUND\r\n"
            b'Content-Disposition: form-data; name="boq_file"; '
            b'filename="a.csv"\r\n\r\ncode,qty\r\nA,1\r\n'
            b"--BOUND\r\n"
            b'Content-Disposition: form-data; name="boq_file"; '
            b'filename="b.csv"\r\n\r\ncode,qty\r\nB,2\r\n'
            b"--BOUND--\r\n"
        )
        with self.assertRaises(ValueError) as caught:
            parse_body("multipart/form-data; boundary=BOUND", body)
        self.assertIn("boq_file", str(caught.exception))

    def test_name_sent_as_field_and_file_refused_naming_it(self):
        body = (
            b"--BOUND\r\n"
            b'Content-Disposition: form-data; name="encoding"\r\n\r\n'
            b"utf-8\r\n"
            b"--BOUND\r\n"
            b'Content-Disposition: form-data; name="encoding"; '
            b'filename="x.csv"\r\n\r\ncode,qty\r\n'
            b"--BOUND--\r\n"
        )
        with self.assertRaises(ValueError) as caught:
            parse_body("multipart/form-data; boundary=BOUND", body)
        self.assertIn("encoding", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
