"""Grievances list register (SPD Appendix B(k)).

Hand figures: G-1 worker sea_sh resolved; G-2 community
not_sea_sh resolved; G-3 worker not_sea_sh unresolved;
G-4 community sea_sh unresolved; G-5 worker not_sea_sh
resolved. Standing 5, worker 3, community 2, SEA/SH
allegations 2, resolved 3, unresolved 2. Cancel G-5:
standing 4, worker 2, resolved 2; restore back. Correct
G-3 to resolved: resolved 4, unresolved 1, history keeps
unresolved.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class GrievancesMetric2584Test(unittest.TestCase):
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
            "category": ["worker"],
            "allegation_state": ["sea_sh"],
            "date_received": ["2027-02-03"],
            "complainant_age": ["34"],
            "complainant_sex": ["female"],
            "how_received": ["hotline"],
            "referred_to": ["social specialist"],
            "resolution_state": ["resolved"],
            "resolution": ["referred and closed with complainant"],
            "resolution_date": ["2027-02-17"],
            "reported_to_complainant_date": ["2027-02-18"],
            "follow_up_state": ["none"],
            "follow_up": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/grievances-metric", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="G-2",
                category="community",
                allegation_state="not_sea_sh",
                date_received="2027-02-04",
                complainant_age="51",
                complainant_sex="male",
                how_received="community center",
                referred_to="site management",
                resolution="dust watering increased",
                resolution_date="2027-02-12",
                reported_to_complainant_date="2027-02-12",
                follow_up_state="required",
                follow_up="check watering weekly",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="G-3",
                allegation_state="not_sea_sh",
                date_received="2027-02-05",
                complainant_age="28",
                complainant_sex="male",
                how_received="suggestion box",
                referred_to="construction management",
                resolution_state="unresolved",
                resolution="",
                resolution_date="",
                reported_to_complainant_date="",
                follow_up_state="required",
                follow_up="interview witnesses",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="G-4",
                category="community",
                date_received="2027-02-06",
                complainant_age="22",
                how_received="community liaison",
                resolution_state="unresolved",
                resolution="",
                resolution_date="",
                reported_to_complainant_date="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="G-5",
                allegation_state="not_sea_sh",
                date_received="2027-02-07",
                complainant_age="40",
                complainant_sex="male",
                how_received="supervisor",
                referred_to="environmentalist",
                resolution="PPE replaced",
                resolution_date="2027-02-09",
                reported_to_complainant_date="2027-02-10",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/grievances-metric")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.grievances_metric_totals(self.cid)
        return (t["standing"], t["worker"], t["community"], t["sea_sh"], t["resolved"], t["unresolved"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 3, 2, 2, 3, 2))
        body = self.page()
        self.assertIn("Appendix B(k)", body)
        self.assertIn("unresolved against Appendix B(k)", body)
        rows = {r["reference"]: r for r in self.store.list_grievances_metric(self.cid)}
        status, *_ = self.post(f"/grievances-metric/{rows['G-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 2, 2, 2, 2, 2))
        status, *_ = self.post(f"/grievances-metric/{rows['G-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/grievances-metric/{rows['G-3']['id']}/correct",
            {
                "category": ["worker"],
                "allegation_state": ["not_sea_sh"],
                "date_received": ["2027-02-05"],
                "complainant_age": ["28"],
                "complainant_sex": ["male"],
                "how_received": ["suggestion box"],
                "referred_to": ["construction management"],
                "resolution_state": ["resolved"],
                "resolution": ["shift roster corrected"],
                "resolution_date": ["2027-02-20"],
                "reported_to_complainant_date": ["2027-02-21"],
                "follow_up_state": ["none"],
                "follow_up": [""],
                "reason": ["resolution completed"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 3, 2, 2, 4, 1))
        row = self.store.get_grievances_metric(rows["G-3"]["id"])
        self.assertIn("unresolved", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "G-9", "reporting_period": ""},
            {"reference": "G-9", "category": ""},
            {"reference": "G-9", "category": "assumed"},
            {"reference": "G-9", "allegation_state": ""},
            {"reference": "G-9", "date_received": "2027-02-30"},
            {"reference": "G-9", "complainant_age": ""},
            {"reference": "G-9", "complainant_age": "-1"},
            {"reference": "G-9", "complainant_age": "3.5"},
            {"reference": "G-9", "complainant_sex": ""},
            {"reference": "G-9", "how_received": ""},
            {"reference": "G-9", "referred_to": ""},
            {"reference": "G-9", "resolution_state": ""},
            {"reference": "G-9", "resolution": ""},
            {"reference": "G-9", "resolution_date": "2027-02-02"},
            {"reference": "G-9", "reported_to_complainant_date": "2027-02-16"},
            {
                "reference": "G-9",
                "resolution_state": "unresolved",
                "resolution_date": "",
                "reported_to_complainant_date": "",
            },
            {
                "reference": "G-9",
                "resolution_state": "unresolved",
                "resolution": "",
                "reported_to_complainant_date": "",
            },
            {"reference": "G-9", "follow_up_state": ""},
            {"reference": "G-9", "follow_up_state": "required"},
            {"reference": "G-9", "follow_up": "check again"},
            {"reference": " g-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.grievances_metric_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/grievances-metric",
            {"reference": ["G-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
