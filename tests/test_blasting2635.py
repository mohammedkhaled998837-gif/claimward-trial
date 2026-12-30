"""Blasting register (Appendix B(m)(iv)).

Hand figures: BL-1..BL-5 counts 3,2,0,4,1 total blasts 10,
occurred BL-1,BL-4 (2), none 3, standing 5. Cancel BL-5:
standing 4, blasts 9, occurred 2, none 2; restore back.
Correct BL-3 to count 2 with locations and occurred:
blasts 12, occurred 3, none 2, history keeps none.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Blasting2635Test(unittest.TestCase):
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
            "reference": ["BL-1"],
            "reporting_period": ["2027-02"],
            "blasts_count": ["3"],
            "locations": ["quarry bench 2, chainage 4+200"],
            "plan_status": ["plan implemented; notices posted, village evacuated before each blast"],
            "incidents_state": ["occurred"],
            "incidents": ["cracked window at nearest house after 12 Feb blast"],
            "cross_reference": ["grievances list G-2"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/blasting", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(reference="BL-2", blasts_count="2", incidents_state="none", incidents="", cross_reference="")[
                0
            ],
            303,
        )
        self.assertEqual(
            self.create(
                reference="BL-3",
                blasts_count="0",
                locations="",
                plan_status="no blasting this period; plan notices remain posted",
                incidents_state="none",
                incidents="",
                cross_reference="",
            )[0],
            303,
        )
        self.assertEqual(self.create(reference="BL-4", blasts_count="4")[0], 303)
        self.assertEqual(
            self.create(reference="BL-5", blasts_count="1", incidents_state="none", incidents="", cross_reference="")[
                0
            ],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/blasting")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.blasting_totals(self.cid)
        return (t["standing"], t["blasts"], t["occurred"], t["none"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 10, 2, 3))
        body = self.page()
        self.assertIn("Appendix B(m)(iv)", body)
        self.assertIn("blasting", body.lower())
        rows = {r["reference"]: r for r in self.store.list_blasting(self.cid)}
        status, *_ = self.post(f"/blasting/{rows['BL-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 9, 2, 2))
        status, *_ = self.post(f"/blasting/{rows['BL-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/blasting/{rows['BL-3']['id']}/correct",
            {
                "blasts_count": ["2"],
                "locations": ["borrow pit north face"],
                "plan_status": ["plan implemented; notices given, area evacuated"],
                "incidents_state": ["occurred"],
                "incidents": ["dust complaint from farm beside borrow pit"],
                "cross_reference": ["dust control record for 2027-02"],
                "reason": ["late blast log received"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 12, 3, 2))
        row = self.store.get_blasting(rows["BL-3"]["id"])
        self.assertIn("none", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "BL-9", "reporting_period": ""},
            {"reference": "BL-9", "blasts_count": ""},
            {"reference": "BL-9", "blasts_count": "-1"},
            {"reference": "BL-9", "blasts_count": "1.5"},
            {"reference": "BL-9", "locations": ""},
            {"reference": "BL-9", "blasts_count": "0"},
            {"reference": "BL-9", "plan_status": ""},
            {"reference": "BL-9", "incidents_state": ""},
            {"reference": "BL-9", "incidents_state": "assumed"},
            {"reference": "BL-9", "incidents": ""},
            {"reference": "BL-9", "cross_reference": ""},
            {"reference": "BL-9", "incidents_state": "none"},
            {"reference": " bl-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.blasting_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/blasting",
            {"reference": ["BL-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
