"""Dispute procedure register (SPD GCC 24.1-24.4).

Hand figures: DSP-1607 PM decision notified 2027-03-01, referred
2027-03-10 (9 days, within 14), Adjudicator decision 2027-04-01
(22 days, within 28) overturned, cost 10 h x 500 + 1000 = 6000
EGP, each half 3000; at as-of 2027-04-30 final and binding.
DSP-1607B referred 2027-03-20 = 19 days, late by 5; no decision,
due 2027-04-17, 13 days overdue at as-of 2027-04-30. DSP-1607C
notified 2027-04-01, never referred, 15 days past the
2027-04-15 deadline at as-of. DSP-1607D decision 2027-03-10 =
33 days after referral, late by 5; arbitration 2027-04-01.
Totals standing 4, not referred 1, awaiting decision 1, decided
2, in arbitration 1, late referral 1, late decision 1.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Disputes1607Test(unittest.TestCase):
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
            "reference": ["DSP-1607"],
            "pm_decision_reference": ["PMD-1"],
            "pm_decision_notified_date": ["2027-03-01"],
            "ground": ["wrongly_taken"],
            "description": ["Deduction for plaster rework"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/disputes", form)

    def act(self, dispute_id, action, **form):
        return self.post(f"/disputes/{dispute_id}/{action}", {k: [v] for k, v in form.items()})

    def build(self):
        for over in (
            {},
            {
                "reference": ["DSP-1607B"],
                "pm_decision_reference": ["PMD-2"],
                "ground": ["outside_authority"],
                "description": ["Instruction beyond contract scope"],
            },
            {
                "reference": ["DSP-1607C"],
                "pm_decision_reference": ["PMD-3"],
                "pm_decision_notified_date": ["2027-04-01"],
                "description": ["Rate reduction"],
            },
            {
                "reference": ["DSP-1607D"],
                "pm_decision_reference": ["PMD-4"],
                "pm_decision_notified_date": ["2027-02-01"],
                "description": ["Extension refusal"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())
        by_ref = {r["reference"]: r for r in self.store.list_disputes(self.cid)}
        first, second, third, fourth = (
            by_ref["DSP-1607"],
            by_ref["DSP-1607B"],
            by_ref["DSP-1607C"],
            by_ref["DSP-1607D"],
        )
        for did, action, form in (
            (first["id"], "refer", {"referral_date": "2027-03-10"}),
            (
                first["id"],
                "decide",
                {
                    "decision_date": "2027-04-01",
                    "outcome": "pm_decision_overturned",
                    "summary": "Deduction not justified",
                },
            ),
            (
                first["id"],
                "cost",
                {"hours": "10", "hourly_rate": "500", "expenses": "1000", "currency": "EGP"},
            ),
            (second["id"], "refer", {"referral_date": "2027-03-20"}),
            (fourth["id"], "refer", {"referral_date": "2027-02-05"}),
            (
                fourth["id"],
                "decide",
                {
                    "decision_date": "2027-03-10",
                    "outcome": "pm_decision_upheld",
                    "summary": "Extension refusal stands",
                },
            ),
            (
                fourth["id"],
                "arbitrate",
                {
                    "party": "contractor",
                    "arbitration_date": "2027-04-01",
                    "institution": "CRCICA, Cairo",
                },
            ),
        ):
            status, _, payload, _ = self.act(did, action, **form)
            self.assertEqual(status, 303, payload.decode())
        return first, second, third, fourth

    def test_totals_cost_and_as_of_standing(self):
        self.build()
        totals = self.store.dispute_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["not_referred"], 1)
        self.assertEqual(totals["awaiting_decision"], 1)
        self.assertEqual(totals["decided"], 2)
        self.assertEqual(totals["in_arbitration"], 1)
        self.assertEqual(totals["late_referral"], 1)
        self.assertEqual(totals["late_decision"], 1)
        costs = self.store.dispute_cost_totals(self.cid)
        self.assertEqual(costs["EGP"]["total"], Decimal("6000"))
        self.assertEqual(costs["EGP"]["each_half"], Decimal("3000"))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/disputes?as_of=2027-04-30")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("final and binding", text)
        self.assertIn("late by 5 days", text)
        self.assertIn("13 days overdue", text)
        self.assertIn("15 days past", text)
        self.assertIn("in arbitration", text)
        self.assertIn("3000", text)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/disputes")
        self.assertEqual(status, 200)
        self.assertIn("as_of", payload.decode())
        self.assertNotIn("final and binding", payload.decode())
        self.assertNotIn("13 days overdue", payload.decode())

    def test_arabic_data_kept_under_english_page(self):
        # Arabic stays in this test on purpose: user data (names,
        # notes) is free in Arabic while program text is English,
        # so an Arabic description must be stored and shown as
        # written under the English heading.
        status, _, payload, _ = self.create(reference=["DSP-AR"], description=["خصم إعادة محارة ١٢٣"])
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/disputes")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("خصم إعادة محارة ١٢٣", text)
        self.assertIn("Procedure for disputes", text)
        self.assertNotIn("إجراءات المنازعات", text)

    def test_duplicate_variant_and_blank_choices_refused(self):
        self.build()
        status, _, payload, _ = self.create(reference=[" dsp\u2060-1607 "])
        self.assertEqual(status, 400)
        self.assertIn("DSP-1607", payload.decode())
        status, _, payload, _ = self.create(reference=["DSP-9"], ground=[""])
        self.assertEqual(status, 400)
        self.assertIn("ground", payload.decode())
        self.assertEqual(len(self.store.list_disputes(self.cid)), 4)

    def test_order_second_fact_and_withdraw(self):
        first, second, third, _ = self.build()
        status, _, payload, _ = self.act(third["id"], "refer", referral_date="2027-03-31")
        self.assertEqual(status, 400)
        self.assertIn("2027-04-01", payload.decode())
        self.assertIsNone(self.store.get_dispute(third["id"])["referral_date"])
        status, _, payload, _ = self.act(
            third["id"],
            "decide",
            decision_date="2027-04-10",
            outcome="pm_decision_upheld",
            summary="x",
        )
        self.assertEqual(status, 400)
        self.assertIn("referral", payload.decode())
        status, _, payload, _ = self.act(
            second["id"],
            "arbitrate",
            party="employer",
            arbitration_date="2027-04-01",
            institution="CRCICA, Cairo",
        )
        self.assertEqual(status, 400)
        self.assertIn("decision", payload.decode())
        status, _, payload, _ = self.act(first["id"], "refer", referral_date="2027-03-11")
        self.assertEqual(status, 400)
        self.assertIn("already", payload.decode())
        status, _, payload, _ = self.act(first["id"], "withdraw-cost", reason="wrong invoice")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.dispute_cost_totals(self.cid), {})
        self.assertIn("wrong invoice", self.store.get_dispute(first["id"])["history"])
        status, _, payload, _ = self.act(
            second["id"],
            "cost",
            hours="-1",
            hourly_rate="500",
            expenses="0",
            currency="EGP",
        )
        self.assertEqual(status, 400)
        self.assertIn("hours", payload.decode())

    def test_cancel_restore_and_archive_guard(self):
        first, _, _, _ = self.build()
        status, _, payload, _ = self.act(first["id"], "cancel", reason="duplicate entry")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.dispute_totals(self.cid)["standing"], 3)
        status, _, payload, _ = self.act(first["id"], "restore", reason="was correct")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.dispute_totals(self.cid)["standing"], 4)
        self.store.set_archived(self.cid, True, "closed 1607")
        with self.assertRaises(ValueError):
            self.store.create_dispute(
                self.cid,
                {
                    "reference": "DSP-9",
                    "pm_decision_reference": "PMD-9",
                    "pm_decision_notified_date": "2027-05-01",
                    "ground": "wrongly_taken",
                    "description": "x",
                },
            )
        with self.assertRaises(ValueError):
            self.store.set_dispute_status(first["id"], "cancelled", "no")
