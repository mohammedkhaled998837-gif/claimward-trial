"""Variation quotation register (SPD GCC 42.2).

Hand figures: VQ-1 seven days, request 2027-03-01, deadline
2027-03-08, provided 2027-03-07 on time, EGP 50000, assessed;
VQ-2 seven, provided 2027-03-10 late by 2, EGP 30000, not yet
assessed; VQ-3 longer 14, deadline 2027-03-15, provided
2027-03-15 on time, USD 4000, assessed; VQ-4 seven not_yet;
VQ-5 longer 10 not_yet. Standing 5, provided 3, not yet 2,
seven 3, longer 2, on time 2, late 1, assessed 2, awaiting
assessment 1, EGP 80000, USD 4000. Cancel VQ-4: standing 4,
not yet 1, seven 2; restore back. Correct VQ-4 to provided
2027-03-05 EGP 10000 assessed: provided 4, not yet 1, on
time 3, assessed 3, EGP 90000, history keeps not_yet.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

NOT_YET = {
    "quotation_state": ["not_yet"],
    "provided_date": [""],
    "amount": [""],
    "currency": [""],
    "es_risks": [""],
    "pcc_documents_state": [""],
    "pcc_documents": [""],
    "assessment_state": [""],
    "assessment_date": [""],
    "assessment_reference": [""],
}


class VariationQuotations2294Test(unittest.TestCase):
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
            "reference": ["VQ-1"],
            "variation": ["Extra drainage run as typed"],
            "request_date": ["2027-03-01"],
            "period_basis": ["seven_days"],
            "period_days": [""],
            "quotation_state": ["provided"],
            "provided_date": ["2027-03-07"],
            "amount": ["50000"],
            "currency": ["EGP"],
            "es_risks": ["Dust and spoil disposal as typed"],
            "pcc_documents_state": ["specified_in_pcc"],
            "pcc_documents": ["Method statement as typed"],
            "assessment_state": ["assessed"],
            "assessment_date": ["2027-03-09"],
            "assessment_reference": ["PM assessment as typed"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/variation-quotations", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/variation-quotations/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        rows = [
            {},
            {
                "reference": ["VQ-2"],
                "provided_date": ["2027-03-10"],
                "amount": ["30000"],
                "pcc_documents_state": ["none_specified_in_pcc"],
                "pcc_documents": [""],
                "assessment_state": ["not_yet_assessed"],
                "assessment_date": [""],
                "assessment_reference": [""],
            },
            {
                "reference": ["VQ-3"],
                "period_basis": ["longer_pm_stated"],
                "period_days": ["14"],
                "provided_date": ["2027-03-15"],
                "amount": ["4000"],
                "currency": ["USD"],
                "assessment_date": ["2027-03-16"],
            },
            {"reference": ["VQ-4"], **NOT_YET},
            {
                "reference": ["VQ-5"],
                "period_basis": ["longer_pm_stated"],
                "period_days": ["10"],
                **NOT_YET,
            },
        ]
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def totals(self):
        return self.store.variation_quotation_totals(self.cid)

    def test_hand_calc_cancel_restore_correct(self):
        self.seed()
        totals = self.totals()
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["provided"], 3)
        self.assertEqual(totals["not_yet"], 2)
        self.assertEqual(totals["seven_days"], 3)
        self.assertEqual(totals["longer_pm_stated"], 2)
        self.assertEqual(totals["on_time"], 2)
        self.assertEqual(totals["late"], 1)
        self.assertEqual(totals["assessed"], 2)
        self.assertEqual(totals["awaiting_assessment"], 1)
        self.assertEqual(totals["by_currency"], {"EGP": Decimal("80000"), "USD": Decimal("4000")})
        rows = self.store.list_variation_quotations(self.cid)
        by_ref = {r["reference"]: r for r in rows}
        self.assertEqual(by_ref["VQ-1"]["deadline_date"], "2027-03-08")
        self.assertEqual(by_ref["VQ-3"]["deadline_date"], "2027-03-15")
        status, _, payload, _ = self.act(by_ref["VQ-4"]["id"], "cancel", reason="request withdrawn")
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual((totals["standing"], totals["not_yet"], totals["seven_days"]), (4, 1, 2))
        status, _, payload, _ = self.act(by_ref["VQ-4"]["id"], "restore", reason="request reinstated")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals()["standing"], 5)
        status, _, payload, _ = self.act(
            by_ref["VQ-4"]["id"],
            "correct",
            quotation_state="provided",
            provided_date="2027-03-05",
            amount="10000",
            currency="EGP",
            es_risks="Noise as typed",
            pcc_documents_state="none_specified_in_pcc",
            pcc_documents="",
            assessment_state="assessed",
            assessment_date="2027-03-06",
            assessment_reference="PM assessment as typed",
            reason="quotation given and assessed",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual((totals["provided"], totals["not_yet"], totals["on_time"], totals["assessed"]), (4, 1, 3, 3))
        self.assertEqual(totals["by_currency"]["EGP"], Decimal("90000"))
        row = self.store.get_variation_quotation(by_ref["VQ-4"]["id"])
        self.assertIn("not_yet", row["history"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/variation-quotations")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 42.2", text)
        self.assertIn("VQ-2", text)
        self.assertIn("late by 2", text)

    def test_refusals_store_nothing(self):
        self.seed()
        cases = [
            {"reference": [" vq-1 "]},
            {"reference": ["VQ-9"], "variation": [""]},
            {"reference": ["VQ-9"], "request_date": [""]},
            {"reference": ["VQ-9"], "period_basis": [""]},
            {"reference": ["VQ-9"], "period_days": ["7"]},
            {"reference": ["VQ-9"], "period_basis": ["longer_pm_stated"], "period_days": [""]},
            {"reference": ["VQ-9"], "period_basis": ["longer_pm_stated"], "period_days": ["7"]},
            {"reference": ["VQ-9"], "period_basis": ["longer_pm_stated"], "period_days": ["3"]},
            {"reference": ["VQ-9"], "quotation_state": [""]},
            {"reference": ["VQ-9"], "provided_date": ["2027-02-28"]},
            {"reference": ["VQ-9"], "amount": [""]},
            {"reference": ["VQ-9"], "amount": ["0"]},
            {"reference": ["VQ-9"], "amount": ["-5"]},
            {"reference": ["VQ-9"], "currency": [""]},
            {"reference": ["VQ-9"], "es_risks": [""]},
            {"reference": ["VQ-9"], "pcc_documents_state": [""]},
            {"reference": ["VQ-9"], "pcc_documents": [""]},
            {"reference": ["VQ-9"], "pcc_documents_state": ["none_specified_in_pcc"]},
            {"reference": ["VQ-9"], "assessment_state": [""]},
            {"reference": ["VQ-9"], "assessment_date": ["2027-03-06"]},
            {"reference": ["VQ-9"], "assessment_reference": [""]},
            {"reference": ["VQ-9"], "assessment_state": ["not_yet_assessed"]},
            {"reference": ["VQ-9"], **NOT_YET, "amount": ["100"]},
            {"reference": ["VQ-9"], **NOT_YET, "assessment_state": ["assessed"]},
        ]
        for case in cases:
            status, _, payload, _ = self.create(**case)
            self.assertEqual(status, 400, (case, payload.decode()))
        self.assertEqual(self.totals()["standing"], 5)

    def test_no_token_refused(self):
        status, _, _, _ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/variation-quotations",
            {"reference": ["VQ-1"]},
            None,
        )
        self.assertEqual(status, 403)
