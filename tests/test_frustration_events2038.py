"""Release from performance (SPD GCC 64.1).

Hand figures: FE-1 war outbreak, event 2028-03-01, PM
certificate 2028-03-10, site made safe 2028-03-12 (2 days
after the certificate), work stopped 2028-03-11 (1 day),
work before receiving the certificate 450000.50 plus
committed work afterwards 25000.25 = 475000.75 EGP payable.
FE-2 other event outside both parties' control, no
certificate yet, amounts 0/0 EGP: awaiting certificate.
FE-3 other event, certificate, 10000 + 0 = 10000 USD.
Totals: standing 3, war 1, other 2, certified 2,
awaiting 1, made safe 1, stopped 1; EGP payable
475000.75, USD payable 10000, never mixed.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class FrustrationEvents2038Test(unittest.TestCase):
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
            "reference": ["FE-1"],
            "event_kind": ["war_outbreak"],
            "event_date": ["2028-03-01"],
            "certificate_reference": ["PM-CERT-64"],
            "certificate_date": ["2028-03-10"],
            "site_safe_date": ["2028-03-12"],
            "work_stopped_date": ["2028-03-11"],
            "currency": ["EGP"],
            "work_before_certificate": ["450000.50"],
            "committed_work_after": ["25000.25"],
            "committed_work_description": ["Committed drainage run already ordered"],
            "description": ["War outbreak frustrates the Contract"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/frustration-events", form)

    def build(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference=["FE-2"],
                event_kind=["other_outside_control"],
                event_date=["2028-04-01"],
                certificate_reference=[""],
                certificate_date=[""],
                site_safe_date=[""],
                work_stopped_date=[""],
                work_before_certificate=["0"],
                committed_work_after=["0"],
                committed_work_description=[""],
                description=["Flood event outside both parties control"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["FE-3"],
                event_kind=["other_outside_control"],
                event_date=["2028-05-01"],
                certificate_reference=["PM-CERT-65"],
                certificate_date=["2028-05-06"],
                site_safe_date=[""],
                work_stopped_date=[""],
                currency=["USD"],
                work_before_certificate=["10000"],
                committed_work_after=["0"],
                committed_work_description=[""],
                description=["Embargo event outside both parties control"],
            )[0],
            303,
        )

    def test_hand_figures_and_totals(self):
        self.build()
        rows = {r["reference"]: r for r in self.store.list_frustration_events(self.cid)}
        from claimward.store_frustration_events import frustration_standing, payable_total

        self.assertEqual(payable_total(rows["FE-1"]), Decimal("475000.75"))
        self.assertEqual(payable_total(rows["FE-2"]), Decimal("0"))
        self.assertEqual(payable_total(rows["FE-3"]), Decimal("10000"))
        self.assertIn("2 day(s) after the certificate", frustration_standing(rows["FE-1"], None))
        self.assertIn("1 day(s) after the certificate", frustration_standing(rows["FE-1"], None))
        self.assertIn("awaiting", frustration_standing(rows["FE-2"], None))
        self.assertIn("9 day(s)", frustration_standing(rows["FE-2"], "2028-04-10"))
        totals = self.store.frustration_event_totals(self.cid, "2028-04-10")
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["per_kind"], {"war_outbreak": 1, "other_outside_control": 2})
        self.assertEqual(totals["certified"], 2)
        self.assertEqual(totals["awaiting_certificate"], 1)
        self.assertEqual(totals["site_made_safe"], 1)
        self.assertEqual(totals["work_stopped"], 1)
        self.assertEqual(totals["by_currency"]["EGP"], Decimal("475000.75"))
        self.assertEqual(totals["by_currency"]["USD"], Decimal("10000"))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/frustration-events?as_of=2028-04-10")
        self.assertEqual(status, 200)
        self.assertIn("GCC 64.1", payload.decode())
        self.assertIn("475000.75", payload.decode())

    def test_refusals_store_nothing(self):
        self.build()
        bad = (
            {"reference": ["FE-1⁠"]},
            {"reference": ["FE-X1"], "event_kind": [""]},
            {"reference": ["FE-X2"], "certificate_date": [""]},
            {"reference": ["FE-X3"], "certificate_reference": [""]},
            {"reference": ["FE-X4"], "certificate_date": ["2028-02-01"]},
            {"reference": ["FE-X5"], "site_safe_date": ["2028-03-09"]},
            {"reference": ["FE-X6"], "work_stopped_date": ["2028-03-09"]},
            {
                "reference": ["FE-X7"],
                "certificate_reference": [""],
                "certificate_date": [""],
                "site_safe_date": ["2028-03-12"],
                "work_stopped_date": [""],
                "work_before_certificate": ["0"],
                "committed_work_after": ["0"],
                "committed_work_description": [""],
            },
            {
                "reference": ["FE-X8"],
                "certificate_reference": [""],
                "certificate_date": [""],
                "site_safe_date": [""],
                "work_stopped_date": [""],
            },
            {"reference": ["FE-X9"], "committed_work_description": [""]},
            {
                "reference": ["FE-X10"],
                "committed_work_after": ["0"],
                "committed_work_description": ["named but zero"],
            },
            {"reference": ["FE-X11"], "work_before_certificate": ["-1"]},
            {"reference": ["FE-X12"], "currency": [""]},
            {"reference": ["FE-X13"], "description": [""]},
        )
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.frustration_event_totals(self.cid, None)["standing"], 3)

    def test_cancel_restore_correct(self):
        self.build()
        row = [r for r in self.store.list_frustration_events(self.cid) if r["reference"] == "FE-3"][0]
        status, *_ = self.post(f"/frustration-events/{row['id']}/cancel", {"reason": ["recorded in error"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.store.frustration_event_totals(self.cid, None)["standing"], 2)
        status, *_ = self.post(f"/frustration-events/{row['id']}/restore", {"reason": ["reinstated"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.store.frustration_event_totals(self.cid, None)["standing"], 3)
        status, *_ = self.post(
            f"/frustration-events/{row['id']}/correct",
            {"description": ["Corrected description"], "reason": ["typo"]},
        )
        self.assertEqual(status, 303)
        self.assertIn("Corrected description", self.store.get_frustration_event(row["id"])["description"])


if __name__ == "__main__":
    unittest.main()
