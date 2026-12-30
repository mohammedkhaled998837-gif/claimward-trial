"""Progress report ES metrics register (SPD GCC 30.4).

Hand figures: PR-1 appendix included cyber stated; PR-2
appendix not yet, cyber not stated; PR-3 specification
otherwise included stated; PR-4 appendix included not stated;
PR-5 otherwise not yet stated. Standing 5, appendix 3,
otherwise 2, included 3, not yet 2, cyber stated 3, not
stated 2. Cancel PR-4: standing 4, appendix 2, included 2,
not stated 1; restore back. Correct PR-2 to included:
included 4, not yet 1, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ProgressEsMetrics2246Test(unittest.TestCase):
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
            "reference": ["PR-1"],
            "report_period": ["2027-01"],
            "report_date": ["2027-02-05"],
            "es_basis": ["appendix_b"],
            "specification_reference": [""],
            "es_state": ["included"],
            "es_detail": ["Appendix B ES metrics table attached as typed"],
            "cyber_pcc_state": ["stated_in_pcc"],
            "cyber_compliance_status": ["Compliant as typed by the engineer"],
            "cyber_foreseeable_risk": ["Phishing of site mailbox as typed"],
            "cyber_mitigation": ["MFA and briefing as typed"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/progress-es-metrics", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/progress-es-metrics/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        rows = [
            {},
            {
                "reference": ["PR-2"],
                "report_period": ["2027-02"],
                "es_state": ["not_yet"],
                "es_detail": [""],
                "cyber_pcc_state": ["not_stated_in_pcc"],
                "cyber_compliance_status": [""],
                "cyber_foreseeable_risk": [""],
                "cyber_mitigation": [""],
            },
            {
                "reference": ["PR-3"],
                "report_period": ["2027-03"],
                "es_basis": ["specification_otherwise"],
                "specification_reference": ["Specification section as typed"],
            },
            {
                "reference": ["PR-4"],
                "report_period": ["2027-04"],
                "cyber_pcc_state": ["not_stated_in_pcc"],
                "cyber_compliance_status": [""],
                "cyber_foreseeable_risk": [""],
                "cyber_mitigation": [""],
            },
            {
                "reference": ["PR-5"],
                "report_period": ["2027-05"],
                "es_basis": ["specification_otherwise"],
                "specification_reference": ["Specification section as typed"],
                "es_state": ["not_yet"],
                "es_detail": [""],
            },
        ]
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def totals(self):
        return self.store.progress_es_metrics_totals(self.cid)

    def test_hand_calc_cancel_restore_correct(self):
        self.seed()
        totals = self.totals()
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["appendix_b"], 3)
        self.assertEqual(totals["specification_otherwise"], 2)
        self.assertEqual(totals["included"], 3)
        self.assertEqual(totals["not_yet"], 2)
        self.assertEqual(totals["cyber_stated"], 3)
        self.assertEqual(totals["cyber_not_stated"], 2)
        rows = self.store.list_progress_es_metrics(self.cid)
        by_ref = {r["reference"]: r for r in rows}
        status, _, payload, _ = self.act(by_ref["PR-4"]["id"], "cancel", reason="duplicate report")
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual(
            (totals["standing"], totals["appendix_b"], totals["included"], totals["cyber_not_stated"]),
            (4, 2, 2, 1),
        )
        status, _, payload, _ = self.act(by_ref["PR-4"]["id"], "restore", reason="report reinstated")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals()["standing"], 5)
        status, _, payload, _ = self.act(
            by_ref["PR-2"]["id"],
            "correct",
            es_state="included",
            es_detail="Appendix B ES metrics table now attached",
            cyber_pcc_state="not_stated_in_pcc",
            cyber_compliance_status="",
            cyber_foreseeable_risk="",
            cyber_mitigation="",
            reason="metrics included",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual((totals["included"], totals["not_yet"]), (4, 1))
        row = self.store.get_progress_es_metrics(by_ref["PR-2"]["id"])
        self.assertIn("not_yet", row["history"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/progress-es-metrics")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 30.4", text)
        self.assertIn("PR-2", text)

    def test_refusals_store_nothing(self):
        self.seed()
        cases = [
            {"reference": [" pr-1 "]},
            {"reference": ["PR-9"], "report_period": [""]},
            {"reference": ["PR-9"], "report_date": [""]},
            {"reference": ["PR-9"], "es_basis": [""]},
            {"reference": ["PR-9"], "es_basis": ["pcc"]},
            {"reference": ["PR-9"], "specification_reference": ["carried"]},
            {
                "reference": ["PR-9"],
                "es_basis": ["specification_otherwise"],
                "specification_reference": [""],
            },
            {"reference": ["PR-9"], "es_state": [""]},
            {"reference": ["PR-9"], "es_detail": [""]},
            {"reference": ["PR-9"], "es_state": ["not_yet"]},
            {"reference": ["PR-9"], "cyber_pcc_state": [""]},
            {"reference": ["PR-9"], "cyber_compliance_status": [""]},
            {"reference": ["PR-9"], "cyber_foreseeable_risk": [""]},
            {"reference": ["PR-9"], "cyber_mitigation": [""]},
            {"reference": ["PR-9"], "cyber_pcc_state": ["not_stated_in_pcc"]},
        ]
        for case in cases:
            status, _, payload, _ = self.create(**case)
            self.assertEqual(status, 400, (case, payload.decode()))
        self.assertEqual(self.totals()["standing"], 5)

    def test_no_token_refused(self):
        status, _, _, _ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/progress-es-metrics",
            {"reference": ["PR-1"]},
            None,
        )
        self.assertEqual(status, 403)
