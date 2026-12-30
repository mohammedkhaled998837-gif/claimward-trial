"""Planned vs actual progress by month, actual from certified value.

Hand calculation: contract 300,000, revised 300,000. Claim 1 to
2027-01-31 certified gross cumulative 110,000; claim 2 to
2027-02-28 adds A20 B50 C10 = 65,000, cumulative 175,000.
2026-12 planned 10%: planned value 30,000, certified 0, actual
0.00%, variance -10.00 points / -30,000.
2027-01 planned 50%: planned value 150,000, actual 36.67%,
variance -13.33 points / -40,000.
2027-02 planned 55%: planned value 165,000, actual 58.33%,
variance +3.33 points / +10,000; corrected to 60%: planned
value 180,000, variance -1.67 points / -5,000.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class MonthlyProgress2930Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())
        self.ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        if path.endswith("/submit"):
            form.setdefault("submitted_date", ["2027-03-01"])
        if path.endswith("/certify"):
            form.setdefault("certificate_date", ["2027-03-05"])
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def certify(self, period_from, period_to, a, b, c):
        form = {
            "period_from": [period_from],
            "period_to": [period_to],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            "delay_days": ["0"],
            f"current_{self.ids['A']}": [a],
            f"current_{self.ids['B']}": [b],
            f"current_{self.ids['C']}": [c],
        }
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        for action in ("submit", "certify"):
            status, _, payload, _ = self.post(f"/claims/{claim_id}/{action}", {})
            self.assertEqual(status, 303, payload.decode())

    def record(self, month, planned):
        return self.post(
            f"/contracts/{self.cid}/program-reports/progress",
            {"month": [month], "planned_percent": [planned]},
        )

    def standing(self):
        return {r["month"]: r for r in self.store.monthly_progress(self.cid) if r["status"] == "standing"}

    def test_monthly_planned_vs_certified_actual(self):
        self.certify("2027-01-01", "2027-01-31", "40", "100", "10")
        self.certify("2027-02-01", "2027-02-28", "20", "50", "10")
        for month, planned in (("2026-12", "10"), ("2027-01", "50"), ("2027-02", "55")):
            status, _, payload, _ = self.record(month, planned)
            self.assertEqual(status, 303, payload.decode())
        rows = self.standing()
        dec, jan, feb = rows["2026-12"], rows["2027-01"], rows["2027-02"]
        self.assertEqual(dec["planned_value"], D("30000"))
        self.assertEqual(dec["certified_value"], D("0"))
        self.assertEqual(dec["actual_percent"], D("0.00"))
        self.assertEqual(dec["variance_points"], D("-10.00"))
        self.assertEqual(dec["variance_value"], D("-30000"))
        self.assertEqual(jan["planned_value"], D("150000"))
        self.assertEqual(jan["certified_value"], D("110000"))
        self.assertEqual(jan["actual_percent"], D("36.67"))
        self.assertEqual(jan["variance_points"], D("-13.33"))
        self.assertEqual(jan["variance_value"], D("-40000"))
        self.assertEqual(feb["planned_value"], D("165000"))
        self.assertEqual(feb["certified_value"], D("175000"))
        self.assertEqual(feb["actual_percent"], D("58.33"))
        self.assertEqual(feb["variance_points"], D("3.33"))
        self.assertEqual(feb["variance_value"], D("10000"))

        status, _, payload, _ = self.get(f"/contracts/{self.cid}/program-reports")
        text = payload.decode()
        self.assertEqual(status, 200, text)
        for needle in ("2027-01", "36.67", "-13.33", "58.33", "behind plan", "ahead of plan"):
            self.assertIn(needle, text)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/program-reports/progress.csv")
        self.assertEqual(status, 200, payload.decode())
        csv_text = payload.decode("utf-8-sig")
        self.assertIn("2027-01,50,150000,110000,36.67,-13.33,-40000", csv_text)
        self.assertIn("2027-02,55,165000,175000,58.33,3.33,10000", csv_text)

        # Correct February's planned percent with a reason.
        status, _, payload, _ = self.post(
            f"/progress-months/{feb['id']}/correct",
            {"planned_percent": ["60"], "reason": ["revised program approved"]},
        )
        self.assertEqual(status, 303, payload.decode())
        feb = self.standing()["2027-02"]
        self.assertEqual(feb["planned_value"], D("180000"))
        self.assertEqual(feb["variance_points"], D("-1.67"))
        self.assertEqual(feb["variance_value"], D("-5000"))
        self.assertIn("revised program approved", feb["history"])

        # Cancel December: out of the standing table; restore: back.
        status, _, payload, _ = self.post(f"/progress-months/{dec['id']}/cancel", {"reason": ["before commencement"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertNotIn("2026-12", self.standing())
        status, _, payload, _ = self.post(f"/progress-months/{dec['id']}/restore", {"reason": ["month stands"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertIn("2026-12", self.standing())

    def test_refusals_store_nothing(self):
        status, _, payload, _ = self.record("2027-01", "50")
        self.assertEqual(status, 303, payload.decode())
        for month, planned, needle in (
            ("2027-01", "60", "2027-01"),
            ("2027-03", "", "planned_percent"),
            ("2027-03", "101", "101"),
            ("2027-13", "10", "2027-13"),
            ("0000-01", "10", "0000-01"),
            ("Jan", "10", "month"),
        ):
            status, _, payload, _ = self.record(month, planned)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode())
        self.assertEqual(sorted(self.standing()), ["2027-01"])


if __name__ == "__main__":
    unittest.main()
