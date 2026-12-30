"""BOQ code / payment reference identity + currency history.

'A437', 'a437', 'A<ZWSP>437' and the decomposed-accent spelling are
one BOQ item, never invisible twins; the same identity holds for a
main payment reference.  Changing the contract currency after claims
were submitted/certified or payments recorded would relabel frozen
history, so it needs an explicit confirm_currency_change naming the
old and new currency; without it nothing is saved.
"""

import unittest
from decimal import Decimal

from claimward import importing
from tests.test_payalloc129 import PayAlloc129Test

D = Decimal
ZWSP = "​"


class BoqCodeIdentity437Test(unittest.TestCase):
    def test_boq_zwsp_variant_of_existing_refused(self):
        data = ("code,description,unit,qty,rate\nA" + ZWSP + "437,خرسانة,m3,10,100\n").encode()
        rows, errors, _ = importing.parse_boq("b.csv", data, existing_codes=["A437"])
        self.assertEqual(rows, [])
        self.assertTrue(any("already exists" in e["message"] and "A437" in e["message"] for e in errors), errors)

    def test_boq_zwsp_variant_within_file_duplicate(self):
        data = (
            "code,description,unit,qty,rate\nX437,خرسانة,m3,10,100\nX" + ZWSP + "437,خرسانة تانية,m3,5,100\n"
        ).encode()
        rows, errors, _ = importing.parse_boq("b.csv", data)
        self.assertEqual([r["code"] for r in rows], ["X437"])
        self.assertTrue(any(e["row"] == 3 and "duplicate" in e["message"] for e in errors), errors)

    def test_boq_decomposed_accent_variant_refused(self):
        # Stored composed 'Café437'; file carries decomposed e + accent.
        data = ("code,description,unit,qty,rate\nCafé437,خرسانة,m3,10,100\n").encode()
        rows, errors, _ = importing.parse_boq("b.csv", data, existing_codes=["Café437"])
        self.assertEqual(rows, [])
        self.assertTrue(any("already exists" in e["message"] for e in errors), errors)

    def test_measurement_zwsp_variant_lands_on_item(self):
        data = ("code,current_qty,date\nA" + ZWSP + "437,4,2027-03-15\n").encode()
        rows, errors, _ = importing.parse_measurements("m.csv", data, ["A437"])
        self.assertEqual(errors, [])
        self.assertEqual(rows[0]["code"], "A437")


class PaymentAndCurrency437Test(PayAlloc129Test):
    def test_payment_reference_variants_refused(self):
        self.store.record_payment(self.cid, "PAY437", "2027-03-01", D("1000"), [(self.cl1, D("1000"))])
        for variant in ("pay437", "PAY" + ZWSP + "437", " PAY437 "):
            with self.assertRaises(ValueError) as ctx:
                self.store.record_payment(self.cid, variant, "2027-03-02", D("1000"), [(self.cl1, D("1000"))])
            self.assertIn("PAY437", str(ctx.exception))
            self.assertEqual(len(self.store.list_payments(self.cid)), 1)
        # A genuinely different reference still records.
        self.store.record_payment(self.cid, "PAY438", "2027-03-03", D("1000"), [(self.cl1, D("1000"))])
        self.assertEqual(len(self.store.list_payments(self.cid)), 2)

    def test_currency_change_after_certified_needs_confirm(self):
        # setUp contract currency EGP with two certified claims.
        with self.assertRaises(ValueError) as ctx:
            self.store.update_contract_settings(self.cid, {"currency": "USD437"})
        msg = str(ctx.exception)
        for named in ("EGP", "USD437", "confirm_currency_change", "Nothing was saved"):
            self.assertIn(named, msg)
        self.assertEqual(self.store.get_contract(self.cid)["currency"], "EGP")
        # Explicit confirmation records the correction.
        self.store.update_contract_settings(self.cid, {"currency": "USD437", "confirm_currency_change": "1"})
        self.assertEqual(self.store.get_contract(self.cid)["currency"], "USD437")

    def test_currency_change_before_history_and_variant_spelling(self):
        fresh = self._contract("Fresh437")
        self.store.update_contract_settings(fresh, {"currency": "USD437"})
        self.assertEqual(self.store.get_contract(fresh)["currency"], "USD437")
        # Same currency, case/zero-width spelling only: no confirm
        # needed even with certified history (cid is EGP).
        self.store.update_contract_settings(self.cid, {"currency": "eg" + ZWSP + "p"})
        self.assertEqual(self.store.get_contract(self.cid)["currency"], "eg" + ZWSP + "p")

    def test_settings_screen_shows_unchecked_currency_confirm(self):
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/settings")
        self.assertEqual(status, 200)
        text = payload.decode("utf-8")
        self.assertIn("confirm_currency_change", text)
        self.assertNotIn("name='confirm_currency_change' value='1' checked", text)


if __name__ == "__main__":
    unittest.main()
