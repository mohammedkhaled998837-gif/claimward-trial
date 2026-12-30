"""Dayworks register (SPD GCC 55.1-55.3).

Lines now name their category explicitly and each form writes its
percentage (0 here, so every figure below is unchanged).

Hand figures: instruction DW-1351 dated 2027-01-05, EGP.
Form F-1 work 2027-01-10: labour 16 x 250 = 4,000, plant
8 x 600 = 4,800, amount 8,800; signed 2027-01-12, within two
days of the work, so payable.
Form F-2 work 2027-01-20: materials 10 x 300 = 3,000, unsigned,
so not payable (GCC 55.3).
Form F-3 work 2027-01-08 under instruction DW-1351-B dated
2027-01-09: labour 4 x 250 = 1,000, signed 2027-01-10, but the
work was not instructed in advance (GCC 55.1), so not payable.
Form F-4 work 2027-01-15: labour 8 x 250 = 2,000, signed
2027-01-20, five days after the work: late by 3 days against
GCC 55.2, still signed and payable, named late.
Payable total EGP = 8,800 + 2,000 = 10,800, of which signed
late 2,000.  Not payable EGP = 3,000 + 1,000 = 4,000.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Dayworks1351Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def instruction(self, **over):
        form = {
            "reference": ["DW-1351"],
            "instruction_date": ["2027-01-05"],
            "description": ["additional dewatering"],
            "currency": ["EGP"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/dayworks", form)

    def form(self, instruction_id, **over):
        form = {
            "reference": ["F-1"],
            "work_date": ["2027-01-10"],
            "percentage": ["0"],
            "lines": ["labour | gang | hour | 16 | 250\nplant | pump | hour | 8 | 600"],
        }
        form.update(over)
        return self.post(f"/daywork-instructions/{instruction_id}/forms", form)

    def sign(self, form_id, signed_date="2027-01-12", signer="PM office"):
        return self.post(
            f"/daywork-forms/{form_id}/sign",
            {"signed_date": [signed_date], "signer": [signer]},
        )

    def build(self):
        status, _, payload, _ = self.instruction()
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.instruction(reference=["DW-1351-B"], instruction_date=["2027-01-09"])
        self.assertEqual(status, 303, payload.decode())
        first, second = self.store.list_daywork_instructions(self.cid)
        for instruction_id, over in (
            (first["id"], {}),
            (
                first["id"],
                {
                    "reference": ["F-2"],
                    "work_date": ["2027-01-20"],
                    "lines": ["material | cement | bag | 10 | 300"],
                },
            ),
            (
                second["id"],
                {
                    "reference": ["F-3"],
                    "work_date": ["2027-01-08"],
                    "lines": ["labour | gang | hour | 4 | 250"],
                },
            ),
            (
                first["id"],
                {
                    "reference": ["F-4"],
                    "work_date": ["2027-01-15"],
                    "lines": ["labour | gang | hour | 8 | 250"],
                },
            ),
        ):
            status, _, payload, _ = self.form(instruction_id, **over)
            self.assertEqual(status, 303, payload.decode())
        forms = {f["reference"]: f for f in self.store.list_daywork_forms(self.cid)}
        self.assertEqual(Decimal(forms["F-1"]["amount"]), Decimal("8800"))
        for reference, signed in (("F-1", "2027-01-12"), ("F-3", "2027-01-10"), ("F-4", "2027-01-20")):
            status, _, payload, _ = self.sign(forms[reference]["id"], signed)
            self.assertEqual(status, 303, payload.decode())
        return first, second, forms

    def test_payable_totals_and_named_reasons(self):
        self.build()
        totals = self.store.daywork_totals(self.cid)
        self.assertEqual(totals["EGP"]["payable"], Decimal("10800"))
        self.assertEqual(totals["EGP"]["signed_late"], Decimal("2000"))
        self.assertEqual(totals["EGP"]["not_payable"], Decimal("4000"))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/dayworks")
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode()
        for needle in (
            "8,800.00",
            "10,800.00",
            "4,000.00",
            "GCC 55.3",
            "GCC 55.1",
            "late by 3",
            "not payable",
        ):
            self.assertIn(needle, text)

    def test_refusals_store_nothing(self):
        status, _, payload, _ = self.instruction()
        self.assertEqual(status, 303, payload.decode())
        instruction_id = self.store.list_daywork_instructions(self.cid)[0]["id"]
        cases = [
            (lambda: self.instruction(reference=[" dw-1351 "]), "DW-1351"),
            (lambda: self.instruction(reference=["DW-2"], currency=[""]), "currency"),
            (lambda: self.instruction(reference=[""], description=["x"]), "reference"),
            (lambda: self.form(instruction_id, lines=["labour | gang | hour |  | 250"]), "line 1"),
            (lambda: self.form(instruction_id, lines=["labour | gang | hour | 0 | 250"]), "line 1"),
            (lambda: self.form(instruction_id, lines=["labour | gang | hour | 2 | -5"]), "line 1"),
            (lambda: self.form(instruction_id, lines=["labour hour 2 250"]), "line 1"),
            (lambda: self.form(instruction_id, work_date=[""]), "work_date"),
        ]
        for call, needle in cases:
            status, _, payload, _ = call()
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode())
        self.assertEqual(len(self.store.list_daywork_instructions(self.cid)), 1)
        self.assertEqual(self.store.list_daywork_forms(self.cid), [])
        status, _, payload, _ = self.form(instruction_id)
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.form(instruction_id, reference=[" f-1 "])
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("F-1", payload.decode())
        self.assertEqual(len(self.store.list_daywork_forms(self.cid)), 1)

    def test_signature_correction_cancel_restore(self):
        _, _, forms = self.build()
        f1 = forms["F-1"]["id"]
        # Signing again without correction is refused by name.
        status, _, payload, _ = self.sign(f1, "2027-01-13")
        self.assertEqual(status, 400, payload.decode())
        # Withdraw the signature with a reason: payable drops.
        status, _, payload, _ = self.post(f"/daywork-forms/{f1}/unsign", {"reason": ["signed copy was for F-9"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.daywork_totals(self.cid)["EGP"]["payable"], Decimal("2000"))
        # Re-sign, then cancel and restore the form with reasons.
        status, _, payload, _ = self.sign(f1, "2027-01-12")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/daywork-forms/{f1}/cancel", {"reason": [""]})
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.post(f"/daywork-forms/{f1}/cancel", {"reason": ["duplicate of VO-3"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.daywork_totals(self.cid)["EGP"]["payable"], Decimal("2000"))
        status, _, payload, _ = self.post(f"/daywork-forms/{f1}/restore", {"reason": ["VO-3 withdrawn"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.daywork_totals(self.cid)["EGP"]["payable"], Decimal("10800"))
        history = self.store.get_daywork_form(f1)["history"]
        self.assertIn("signed copy was for F-9", history)
        self.assertIn("duplicate of VO-3", history)

    def test_archived_contract_refuses(self):
        first, _, forms = self.build()
        self.store.set_archived(self.cid, True, "closed 1351")
        for call in (
            lambda: self.instruction(reference=["DW-9"]),
            lambda: self.form(first["id"], reference=["F-9"]),
            lambda: self.sign(forms["F-2"]["id"], "2027-01-21"),
            lambda: self.post(f"/daywork-forms/{forms['F-1']['id']}/cancel", {"reason": ["x"]}),
            lambda: self.post(f"/daywork-instructions/{first['id']}/cancel", {"reason": ["x"]}),
        ):
            status, _, payload, _ = call()
            self.assertEqual(status, 400, payload.decode())
            self.assertIn("archived", payload.decode())


if __name__ == "__main__":
    unittest.main()
