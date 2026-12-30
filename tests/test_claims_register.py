"""Claims/prolongation register + FAR EPA limits.

Fixture CL-01: claimed 48750.75, assessed/certified 41250.25.
"""

import unittest
from decimal import Decimal

from claimward import domain
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

LINES = [
    {
        "description_ar": "طاقم",
        "description_en": "Staff",
        "quantity": "1",
        "rate": "18500.00",
        "assessed_quantity": "1",
        "assessed_rate": "18500.00",
        "assessed_basis": "as claimed",
        "evidence_reference": "EV-01",
    },
    {
        "description_ar": "معدات",
        "description_en": "Idle",
        "quantity": "1",
        "rate": "9200.50",
        "assessed_quantity": "1",
        "assessed_rate": "8000.00",
        "assessed_basis": "standby",
        "evidence_reference": "EV-02",
    },
    {
        "description_ar": "مصاريف",
        "description_en": "Overhead",
        "quantity": "1",
        "rate": "14750.25",
        "assessed_quantity": "1",
        "assessed_rate": "14750.25",
        "assessed_basis": "as claimed",
        "evidence_reference": "EV-03",
    },
    {
        "description_ar": "ربح",
        "description_en": "Profit",
        "quantity": "1",
        "rate": "6300.00",
        "assessed_quantity": "0",
        "assessed_rate": "0.00",
        "assessed_basis": "rejected",
        "evidence_reference": "EV-04",
    },
]


class DomainTest(unittest.TestCase):
    def test_prolongation_columns_never_merge(self):
        out = domain.prolongation_totals(LINES, "line_half_up_2")
        self.assertEqual(out["claimed"], Decimal("48750.75"))
        self.assertEqual(out["assessed"], Decimal("41250.25"))
        self.assertEqual(out["difference"], Decimal("7500.50"))

    def test_blank_rate_named_by_line(self):
        bad = [dict(LINES[0], rate="")]
        with self.assertRaises(ValueError) as ctx:
            domain.prolongation_totals(bad, "line_half_up_2")
        self.assertIn("line 1", str(ctx.exception))

    def test_far_216_4_floor_and_cap_named(self):
        # net change 2% of total price: below 3% floor, named
        out = domain.far_epa_check(
            "far-52.216-4",
            total_contract_price="1000000",
            original_unit_price="100",
            aggregate_increase="5",
            net_change="20000",
        )
        self.assertFalse(out["ok"])
        self.assertIn("3%", " ".join(out["messages"]))
        # aggregate increase 11 > 10% of original unit price 100
        out = domain.far_epa_check(
            "far-52.216-4",
            total_contract_price="1000000",
            original_unit_price="100",
            aggregate_increase="11",
            net_change="50000",
        )
        self.assertFalse(out["ok"])
        self.assertIn("10%", " ".join(out["messages"]))
        self.assertIn("1", " ".join(out["messages"]))  # excess named

    def test_far_216_2_cap_only(self):
        out = domain.far_epa_check(
            "far-52.216-2",
            total_contract_price="1000000",
            original_unit_price="200",
            aggregate_increase="20",
            net_change="1",
        )
        self.assertTrue(out["ok"])


class ScreenTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def post(self, path, form):
        form = dict(form)
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def test_register_flow_and_duplicates(self):
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        cid = int(headers["Location"].rsplit("/", 1)[1])
        form = {
            k: [v]
            for k, v in {
                "number": "CL-01",
                "title_ar": "تأخر الرسومات",
                "title_en": "Late drawings",
                "cause": "employer drawings",
                "event_start": "2027-02-01",
                "event_end": "2027-02-14",
                "notice_date": "2027-02-08",
                "notice_reference": "NOT-2027-014",
                "notice_window_days": "10",
                "eot_days_claimed": "14",
            }.items()
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/claim-events", form)
        self.assertEqual(status, 303, payload.decode())
        # duplicate number and duplicate notice reference refused
        status, _, payload, _ = self.post(f"/contracts/{cid}/claim-events", form)
        self.assertIn("CL-01", payload.decode())
        form2 = dict(form, number=["CL-02"])
        status, _, payload, _ = self.post(f"/contracts/{cid}/claim-events", form2)
        self.assertIn("NOT-2027-014", payload.decode())
        events = self.store.list_claim_events(cid)
        self.assertEqual(len(events), 1)
        eid = events[0]["id"]
        for line in LINES:
            status, _, payload, _ = self.post(f"/claim-events/{eid}/lines", {k: [v] for k, v in line.items()})
            self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}/claim-events", {}, None)
        text = payload.decode()
        self.assertIn("48,750.75", text)
        self.assertIn("41,250.25", text)
        self.assertIn("in time", text)
        # decide partly: granted 9 of 14, certified amount named
        status, _, payload, _ = self.post(
            f"/claim-events/{eid}/decide",
            {
                "decision": ["partly"],
                "eot_days_granted": ["9"],
                "decision_date": ["2027-03-01"],
                "decision_reference": ["DEC-2027-009"],
                "certified_amount": ["41250.25"],
                "certified_in_claim": ["4"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        ev = self.store.list_claim_events(cid)[0]
        self.assertEqual(ev["status"], "decided")
        self.assertEqual(ev["eot_days_granted"], 9)
        # withdraw with reason, reopen with new fact; history kept
        self.post(f"/claim-events/{eid}/withdraw", {"reason": ["duplicate of CL-00"]})
        self.assertEqual(self.store.list_claim_events(cid)[0]["status"], "withdrawn")
        self.post(f"/claim-events/{eid}/reopen", {"reason": ["new drawing register"]})
        ev = self.store.list_claim_events(cid)[0]
        self.assertEqual(ev["status"], "submitted")
        self.assertIn("duplicate of CL-00", ev["history"])
        self.assertIn("new drawing register", ev["history"])


if __name__ == "__main__":
    unittest.main()
