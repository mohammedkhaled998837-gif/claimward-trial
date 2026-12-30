"""Advance payment use register (SPD GCC 53.2).

Hand figures: AU-1 equipment EGP 120000 specifically required
with an invoice copy supplied to the PM and AU-2 materials
EGP 80000 specifically required with another document (delivery
note) supplied are demonstrated permitted use: EGP 200000.
AU-3 mobilization EGP 50000 specifically required with no
evidence yet is not demonstrated. AU-4 other use (office rent)
EGP 30000 and AU-5 plant USD 10000 not specifically required
are not permitted under GCC 53.2 even with invoices. Standing
5, demonstrated 2, not demonstrated 1, not permitted 2. EGP
total 280000 = 200000 + 50000 + 30000; USD total 10000, all
not permitted.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class AdvanceUse2114Test(unittest.TestCase):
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
            "reference": ["AU-1"],
            "use_date": ["2028-02-10"],
            "description": ["Tower crane hire deposit"],
            "purpose": ["equipment"],
            "purpose_other_name": [""],
            "specifically_required": ["specifically_required"],
            "amount": ["120000"],
            "currency": ["EGP"],
            "evidence": ["invoice_copy"],
            "evidence_other_name": [""],
            "evidence_reference": ["INV-9001"],
            "supplied_date": ["2028-02-15"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/advance-use", form)

    def build(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference=["AU-2"],
                description=["Reinforcement steel for raft"],
                purpose=["materials"],
                amount=["80000"],
                evidence=["other_document"],
                evidence_other_name=["delivery note"],
                evidence_reference=["DN-77"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["AU-3"],
                description=["Site cabins and fencing"],
                purpose=["mobilization"],
                amount=["50000"],
                evidence=["none_yet"],
                evidence_reference=[""],
                supplied_date=[""],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["AU-4"],
                description=["Head office rent"],
                purpose=["other"],
                purpose_other_name=["office rent"],
                amount=["30000"],
                evidence_reference=["INV-9004"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["AU-5"],
                description=["Spare generator for another job"],
                purpose=["plant"],
                specifically_required=["not_specifically_required"],
                amount=["10000"],
                currency=["USD"],
                evidence_reference=["INV-9005"],
            )[0],
            303,
        )

    def test_hand_figures_and_totals(self):
        self.build()
        from claimward.store_advance_use import use_standing

        rows = {r["reference"]: r for r in self.store.list_advance_use(self.cid)}
        self.assertIn("demonstrated", use_standing(rows["AU-1"]))
        self.assertIn("GCC 53.2", use_standing(rows["AU-1"]))
        self.assertIn("not yet demonstrated", use_standing(rows["AU-3"]))
        self.assertIn("not permitted", use_standing(rows["AU-4"]))
        self.assertIn("not permitted", use_standing(rows["AU-5"]))
        totals = self.store.advance_use_totals(self.cid)
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["demonstrated"], 2)
        self.assertEqual(totals["not_demonstrated"], 1)
        self.assertEqual(totals["not_permitted"], 2)
        egp = totals["by_currency"]["EGP"]
        self.assertEqual(egp["total"], Decimal("280000"))
        self.assertEqual(egp["demonstrated"], Decimal("200000"))
        self.assertEqual(egp["not_demonstrated"], Decimal("50000"))
        self.assertEqual(egp["not_permitted"], Decimal("30000"))
        usd = totals["by_currency"]["USD"]
        self.assertEqual(usd["total"], Decimal("10000"))
        self.assertEqual(usd["not_permitted"], Decimal("10000"))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/advance-use")
        self.assertEqual(status, 200)
        self.assertIn("GCC 53.2", payload.decode())
        self.assertIn("280000", payload.decode())

    def test_refusals_store_nothing(self):
        self.build()
        bad = (
            {"reference": ["au-1⁠"]},
            {"reference": ["AU-X1"], "description": [""]},
            {"reference": ["AU-X2"], "purpose": [""]},
            {"reference": ["AU-X3"], "purpose": ["other"], "purpose_other_name": [""]},
            {"reference": ["AU-X4"], "purpose_other_name": ["named but listed"]},
            {"reference": ["AU-X5"], "specifically_required": [""]},
            {"reference": ["AU-X6"], "amount": ["0"]},
            {"reference": ["AU-X7"], "amount": ["-5"]},
            {"reference": ["AU-X8"], "currency": [""]},
            {"reference": ["AU-X9"], "evidence": [""]},
            {"reference": ["AU-X10"], "evidence": ["other_document"], "evidence_other_name": [""]},
            {"reference": ["AU-X11"], "evidence_other_name": ["named but invoice"]},
            {"reference": ["AU-X12"], "evidence_reference": [""]},
            {"reference": ["AU-X13"], "supplied_date": [""]},
            {
                "reference": ["AU-X14"],
                "evidence": ["none_yet"],
            },
            {"reference": ["AU-X15"], "use_date": ["2028-13-01"]},
            {"reference": ["AU-X16"], "amount": ["abc"]},
        )
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.advance_use_totals(self.cid)["standing"], 5)

    def test_cancel_restore_correct(self):
        self.build()
        rows = {r["reference"]: r for r in self.store.list_advance_use(self.cid)}
        status, *_ = self.post(f"/advance-use/{rows['AU-3']['id']}/cancel", {"reason": ["recorded in error"]})
        self.assertEqual(status, 303)
        totals = self.store.advance_use_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["by_currency"]["EGP"]["not_demonstrated"], Decimal("0"))
        status, *_ = self.post(f"/advance-use/{rows['AU-3']['id']}/restore", {"reason": ["reinstated"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.store.advance_use_totals(self.cid)["standing"], 5)
        status, *_ = self.post(
            f"/advance-use/{rows['AU-1']['id']}/correct",
            {"amount": ["115000"], "reason": ["invoice amount misread"]},
        )
        self.assertEqual(status, 303)
        row = self.store.get_advance_use(rows["AU-1"]["id"])
        self.assertEqual(Decimal(row["amount"]), Decimal("115000"))
        self.assertIn("120000", row["history"])
        egp = self.store.advance_use_totals(self.cid)["by_currency"]["EGP"]
        self.assertEqual(egp["demonstrated"], Decimal("195000"))
        self.assertEqual(egp["total"], Decimal("275000"))


if __name__ == "__main__":
    unittest.main()
