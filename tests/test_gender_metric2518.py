"""Gender metric register (SPD Appendix B(h)).

Hand figures: G-1 expats 40 total 10 female = 25.00% dealt;
G-2 locals 120/30 = 25.00% dealt; G-3 expats 20/2 = 10.00%
not_yet; G-4 locals 80/16 = 20.00% none; G-5 locals 50/5 =
10.00% dealt. Standing 5; expats 12 of 60 = 20.00%; locals
51 of 250 = 20.40%; dealt 3, not_yet 1, none 1. Cancel
G-5: standing 4, locals 46 of 200 = 23.00%, dealt 2;
restore back. Correct G-3 to 4 female dealt: expats 14 of
60 = 23.33%, dealt 4, not_yet 0, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class GenderMetric2518Test(unittest.TestCase):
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
            "reference": ["G-1"],
            "reporting_period": ["2027-02"],
            "workforce_group": ["expats"],
            "total_workers": ["40"],
            "female_workers": ["10"],
            "issues_state": ["dealt"],
            "issues_text": ["night-shift transport raised; bus added (see grievances)"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/gender-metric", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="G-2",
                workforce_group="locals",
                total_workers="120",
                female_workers="30",
                issues_text="changing-room lock raised; lock fitted",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="G-3",
                total_workers="20",
                female_workers="2",
                issues_state="not_yet",
                issues_text="maternity leave cover raised",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="G-4",
                workforce_group="locals",
                total_workers="80",
                female_workers="16",
                issues_state="none",
                issues_text="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="G-5",
                workforce_group="locals",
                total_workers="50",
                female_workers="5",
                issues_text="equal overtime roster raised; roster republished",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/gender-metric")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.gender_metric_totals(self.cid)
        return (
            t["standing"],
            t["expat_female"],
            t["expat_total"],
            t["expat_percent"],
            t["local_female"],
            t["local_total"],
            t["local_percent"],
            t["dealt"],
            t["not_yet"],
            t["none"],
        )

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 12, 60, "20.00", 51, 250, "20.40", 3, 1, 1))
        body = self.page()
        self.assertIn("Appendix B(h)", body)
        self.assertIn("for expats and locals separately", body)
        self.assertIn("10 female workers of 40 expats (25.00% of workforce)", body)
        self.assertIn("2 female workers of 20 expats (10.00% of workforce)", body)
        rows = {r["reference"]: r for r in self.store.list_gender_metric(self.cid)}
        status, *_ = self.post(f"/gender-metric/{rows['G-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 12, 60, "20.00", 46, 200, "23.00", 2, 1, 1))
        status, *_ = self.post(f"/gender-metric/{rows['G-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/gender-metric/{rows['G-3']['id']}/correct",
            {
                "workforce_group": ["expats"],
                "total_workers": ["20"],
                "female_workers": ["4"],
                "issues_state": ["dealt"],
                "issues_text": ["maternity leave cover raised; cover roster agreed"],
                "reason": ["two more female expats joined; dealing recorded"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 14, 60, "23.33", 51, 250, "20.40", 4, 0, 1))
        row = self.store.get_gender_metric(rows["G-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "G-9", "reporting_period": ""},
            {"reference": "G-9", "workforce_group": ""},
            {"reference": "G-9", "workforce_group": "assumed"},
            {"reference": "G-9", "total_workers": ""},
            {"reference": "G-9", "total_workers": "0"},
            {"reference": "G-9", "total_workers": "-3"},
            {"reference": "G-9", "total_workers": "4.5"},
            {"reference": "G-9", "female_workers": ""},
            {"reference": "G-9", "female_workers": "-1"},
            {"reference": "G-9", "female_workers": "41"},
            {"reference": "G-9", "issues_state": ""},
            {"reference": "G-9", "issues_state": "assumed"},
            {"reference": "G-9", "issues_text": ""},
            {"reference": "G-9", "issues_state": "not_yet", "issues_text": ""},
            {"reference": "G-9", "issues_state": "none"},
            {"reference": " g-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.gender_metric_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/gender-metric",
            {"reference": ["G-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
