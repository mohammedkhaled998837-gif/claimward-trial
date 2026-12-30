"""Liquidated damages overpayment register (SPD GCC 51.2).

Hand figures: LD-1 EGP 100000 paid 2027-01-01 repaid
2027-04-01 (90 days) 10%/365 interest 2465.75; LD-2 EGP 50000
repaid 2027-03-15 (73 days) 5%/365 interest 500.00; LD-3 EGP
30000 not_yet; LD-4 USD 2000 repaid 2027-01-31 (30 days)
12%/360 interest 20.00; LD-5 USD 1000 not_yet. Standing 5,
corrected 3, not yet 2; EGP 180000/2965.75/152965.75, USD
3000/20.00/2020.00. Cancel LD-4: 4/2, USD 1000/0. Correct
LD-3 (45 days, 7.3%/365 -> 270.00): corrected 4, not yet 1,
EGP interest 3235.75, history keeps not_yet.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class LdOverpayments2345Test(unittest.TestCase):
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

    def create(self, **over):
        form = {
            "reference": ["LD-1"],
            "extension_reference": ["EOT-3"],
            "damages_paid_date": ["2027-01-01"],
            "extension_date": ["2027-02-01"],
            "amount": ["100000"],
            "currency": ["EGP"],
            "correction_state": ["corrected"],
            "certificate_reference": ["IPC-9"],
            "repayment_date": ["2027-04-01"],
            "interest_rate_percent": ["10"],
            "day_basis": ["365"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/ld-overpayments", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="LD-2",
                amount="50000",
                repayment_date="2027-03-15",
                interest_rate_percent="5",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="LD-3",
                amount="30000",
                damages_paid_date="2027-02-01",
                extension_date="2027-02-15",
                correction_state="not_yet",
                certificate_reference="",
                repayment_date="",
                interest_rate_percent="",
                day_basis="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="LD-4",
                amount="2000",
                currency="USD",
                extension_date="2027-01-15",
                repayment_date="2027-01-31",
                interest_rate_percent="12",
                day_basis="360",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="LD-5",
                amount="1000",
                currency="USD",
                correction_state="not_yet",
                certificate_reference="",
                repayment_date="",
                interest_rate_percent="",
                day_basis="",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/ld-overpayments")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.ld_overpayment_totals(self.cid)
        self.assertEqual((totals["standing"], totals["corrected"], totals["not_yet"]), (5, 3, 2))
        egp = totals["currencies"]["EGP"]
        self.assertEqual(
            (egp["overpayment"], egp["interest"], egp["corrected_due"]),
            (Decimal("180000"), Decimal("2965.75"), Decimal("152965.75")),
        )
        usd = totals["currencies"]["USD"]
        self.assertEqual(
            (usd["overpayment"], usd["interest"], usd["corrected_due"]),
            (Decimal("3000"), Decimal("20.00"), Decimal("2020.00")),
        )
        body = self.page()
        self.assertIn("GCC 51.2", body)
        self.assertIn("2465.75", body)
        rows = {r["reference"]: r for r in self.store.list_ld_overpayments(self.cid)}
        status, *_ = self.post(f"/ld-overpayments/{rows['LD-4']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        totals = self.store.ld_overpayment_totals(self.cid)
        self.assertEqual((totals["standing"], totals["corrected"]), (4, 2))
        self.assertEqual(totals["currencies"]["USD"]["overpayment"], Decimal("1000"))
        self.assertEqual(totals["currencies"]["USD"]["interest"], Decimal("0"))
        status, *_ = self.post(f"/ld-overpayments/{rows['LD-4']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/ld-overpayments/{rows['LD-3']['id']}/correct",
            {
                "correction_state": ["corrected"],
                "certificate_reference": ["IPC-11"],
                "repayment_date": ["2027-03-18"],
                "interest_rate_percent": ["7.3"],
                "day_basis": ["365"],
                "reason": ["corrected in IPC-11"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.ld_overpayment_totals(self.cid)
        self.assertEqual((totals["corrected"], totals["not_yet"]), (4, 1))
        self.assertEqual(totals["currencies"]["EGP"]["interest"], Decimal("3235.75"))
        row = self.store.get_ld_overpayment(rows["LD-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "LD-9", "extension_reference": ""},
            {"reference": "LD-9", "extension_date": "2026-12-31"},
            {"reference": "LD-9", "amount": "0"},
            {"reference": "LD-9", "amount": "-5"},
            {"reference": "LD-9", "amount": "abc"},
            {"reference": "LD-9", "currency": ""},
            {"reference": "LD-9", "correction_state": ""},
            {"reference": "LD-9", "correction_state": "assumed"},
            {"reference": "LD-9", "certificate_reference": ""},
            {"reference": "LD-9", "repayment_date": "2027-01-15"},
            {"reference": "LD-9", "interest_rate_percent": ""},
            {"reference": "LD-9", "interest_rate_percent": "-1"},
            {"reference": "LD-9", "day_basis": ""},
            {"reference": "LD-9", "day_basis": "364"},
            {
                "reference": "LD-9",
                "correction_state": "not_yet",
                "certificate_reference": "IPC-9",
                "repayment_date": "",
                "interest_rate_percent": "",
                "day_basis": "",
            },
            {"reference": " ld-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.ld_overpayment_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/ld-overpayments",
            {"reference": ["LD-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
