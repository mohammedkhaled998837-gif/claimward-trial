"""Cost of repairs register (SPD GCC 56.1).

Hand figures: RP-1695 works, contractor cause, remedied
2027-03-10 cost 12000.50 EGP. RP-1695B materials, contractor
cause, unremedied. RP-1695C works, other named cause,
remedied 3000 EGP. RP-1695D contractor cause remedied
500 USD. Standing 4, unremedied 1; remedied by cause/currency:
contractor EGP 12000.50, other EGP 3000, contractor USD 500.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Repairs1695Test(unittest.TestCase):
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
            "reference": ["RP-1695"],
            "subject": ["works"],
            "description": ["crane load dropped on slab edge, spalling"],
            "occurrence_date": ["2027-03-01"],
            "cause": ["contractor"],
            "cause_detail": [""],
            "currency": ["EGP"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/repairs", form)

    def remedy(self, rid, **over):
        form = {
            "remedy_date": ["2027-03-10"],
            "repair_cost": ["12000.50"],
            "remedy_description": ["cut out and recast slab edge"],
        }
        form.update(over)
        return self.post(f"/repairs/{rid}/remedy", form)

    def build(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference=["RP-1695B"],
                subject=["materials"],
                description=["cement bags soaked by leaking hose"],
                occurrence_date=["2027-03-03"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["RP-1695C"],
                description=["flood from burst municipal main"],
                occurrence_date=["2027-03-04"],
                cause=["other"],
                cause_detail=["municipal water main burst"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["RP-1695D"],
                description=["imported pump casing cracked in handling"],
                occurrence_date=["2027-03-05"],
                currency=["USD"],
            )[0],
            303,
        )
        rows = self.store.list_repairs(self.cid)
        self.assertEqual(
            [r["reference"] for r in rows],
            ["RP-1695", "RP-1695B", "RP-1695C", "RP-1695D"],
        )
        self.assertEqual(self.remedy(rows[0]["id"])[0], 303)
        self.assertEqual(self.remedy(rows[2]["id"], repair_cost=["3000"])[0], 303)
        self.assertEqual(self.remedy(rows[3]["id"], repair_cost=["500"])[0], 303)
        return rows

    def test_hand_figures_and_page(self):
        self.build()
        totals = self.store.repair_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["unremedied"], 1)
        self.assertEqual(totals["contractor_unremedied"], 1)
        self.assertEqual(
            totals["remedied_cost"],
            {
                ("contractor", "EGP"): Decimal("12000.50"),
                ("other", "EGP"): Decimal("3000"),
                ("contractor", "USD"): Decimal("500"),
            },
        )
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/repairs")
        self.assertEqual(status, 200)
        text = payload.decode()
        for needle in ("GCC 56.1", "12000.50", "RP-1695B", "unremedied"):
            self.assertIn(needle, text)

    def test_refusals_store_nothing(self):
        for over in (
            {"subject": [""]},
            {"cause": [""]},
            {"cause": ["other"], "cause_detail": [""]},
            {"currency": [""]},
            {"occurrence_date": [""]},
            {"description": [""]},
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.list_repairs(self.cid), [])
        self.assertEqual(self.create()[0], 303)
        status, _, payload, _ = self.create(reference=["rp-1695\u2060"])
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_repairs(self.cid)), 1)

    def test_remedy_refusals_and_undo(self):
        rows = self.build()
        rid = rows[1]["id"]
        for over in (
            {"repair_cost": [""]},
            {"repair_cost": ["-5"]},
            {"remedy_date": ["2027-03-01"]},
            {"remedy_description": [""]},
        ):
            status, _, payload, _ = self.remedy(rid, **over)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.repair_totals(self.cid)["unremedied"], 1)
        # second remedy over a recorded one refused
        status, _, _, _ = self.remedy(rows[0]["id"])
        self.assertEqual(status, 400)
        # withdraw remedy with reason, totals fall, history preserved
        status, _, _, _ = self.post(
            f"/repairs/{rows[0]['id']}/withdraw-remedy",
            {"reason": ["cost was for another slab"]},
        )
        self.assertEqual(status, 303)
        totals = self.store.repair_totals(self.cid)
        self.assertEqual(totals["unremedied"], 2)
        self.assertNotIn(("contractor", "EGP"), totals["remedied_cost"])
        row = self.store.get_repair(rows[0]["id"])
        self.assertIn("12000.50", row["history"])
        # cancel / restore with reason
        self.assertEqual(
            self.post(f"/repairs/{rid}/cancel", {"reason": ["duplicate entry"]})[0],
            303,
        )
        self.assertEqual(self.store.repair_totals(self.cid)["standing"], 3)
        self.assertEqual(
            self.post(f"/repairs/{rid}/restore", {"reason": ["not a duplicate"]})[0],
            303,
        )
        self.assertEqual(self.store.repair_totals(self.cid)["standing"], 4)


if __name__ == "__main__":
    unittest.main()
