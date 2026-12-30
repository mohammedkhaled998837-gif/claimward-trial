"""Workers' organizations register (SPD GCC 9.4.17).

Hand figures: WO-1 recognizes provided none; WO-2 recognizes
not_yet none; WO-3 restricts provided none; WO-4 restricts
not_yet occurred; WO-5 recognizes provided occurred. Standing
5, recognizes 3, restricts 2, provided 3, not yet 2, none 3,
occurred 2. Cancel WO-4: standing 4, restricts 1, not yet 1,
occurred 1; restore back. Correct WO-2 to provided: provided
4, not yet 1, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class WorkersOrganizations2225Test(unittest.TestCase):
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
            "reference": ["WO-1"],
            "law_state": ["recognizes"],
            "organization_name": ["site workers association"],
            "personnel_group": ["contractor personnel"],
            "law_reference": ["labor law as written in the contract file"],
            "effective_date": ["2027-02-01"],
            "arrangement_state": ["provided"],
            "arrangement_date": ["2027-02-10"],
            "arrangement_detail": ["wage and hours information for negotiation"],
            "not_influenced": [""],
            "incident_state": ["none"],
            "incident_date": [""],
            "incident_description": [""],
            "incident_action": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/workers-organizations", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="WO-2",
                arrangement_state="not_yet",
                arrangement_date="",
                arrangement_detail="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="WO-3",
                law_state="substantially_restricts",
                organization_name="personnel grievance committee",
                arrangement_detail="alternative means to express grievances",
                not_influenced="yes",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="WO-4",
                law_state="substantially_restricts",
                organization_name="welfare representatives",
                arrangement_state="not_yet",
                arrangement_date="",
                arrangement_detail="",
                incident_state="occurred",
                incident_date="2027-02-20",
                incident_description="representative moved to night shift after raising hours",
                incident_action="shift restored and supervisor warned in writing",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="WO-5",
                incident_state="occurred",
                incident_date="2027-02-25",
                incident_description="association member denied overtime after bargaining",
                incident_action="overtime reinstated and decision recorded",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/workers-organizations")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.workers_organizations_totals(self.cid)
        self.assertEqual(
            (
                totals["standing"],
                totals["recognizes"],
                totals["substantially_restricts"],
                totals["provided"],
                totals["not_yet"],
                totals["none"],
                totals["occurred"],
            ),
            (5, 3, 2, 3, 2, 3, 2),
        )
        body = self.page()
        self.assertIn("not yet provided", body)
        self.assertIn("GCC 9.4.17", body)
        rows = {r["reference"]: r for r in self.store.list_workers_organizations(self.cid)}
        status, *_ = self.post(f"/workers-organizations/{rows['WO-4']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        totals = self.store.workers_organizations_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["substantially_restricts"], totals["not_yet"], totals["occurred"]),
            (4, 1, 1, 1),
        )
        status, *_ = self.post(f"/workers-organizations/{rows['WO-4']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/workers-organizations/{rows['WO-2']['id']}/correct",
            {
                "arrangement_state": ["provided"],
                "arrangement_date": ["2027-03-05"],
                "arrangement_detail": ["negotiation information handed over"],
                "not_influenced": [""],
                "reason": ["information provided"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.workers_organizations_totals(self.cid)
        self.assertEqual((totals["provided"], totals["not_yet"]), (4, 1))
        row = self.store.get_workers_organizations(rows["WO-2"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "WO-9", "law_state": ""},
            {"reference": "WO-9", "law_state": "partially"},
            {"reference": "WO-9", "organization_name": ""},
            {"reference": "WO-9", "personnel_group": ""},
            {"reference": "WO-9", "law_reference": ""},
            {"reference": "WO-9", "arrangement_state": ""},
            {"reference": "WO-9", "arrangement_date": ""},
            {"reference": "WO-9", "arrangement_detail": ""},
            {"reference": "WO-9", "arrangement_state": "not_yet", "arrangement_detail": ""},
            {"reference": "WO-9", "arrangement_date": "2027-01-01"},
            {"reference": "WO-9", "not_influenced": "yes"},
            {
                "reference": "WO-9",
                "law_state": "substantially_restricts",
                "not_influenced": "",
            },
            {
                "reference": "WO-9",
                "law_state": "substantially_restricts",
                "not_influenced": "no",
            },
            {"reference": "WO-9", "incident_state": ""},
            {"reference": "WO-9", "incident_state": "occurred"},
            {
                "reference": "WO-9",
                "incident_state": "occurred",
                "incident_date": "2027-02-20",
                "incident_description": "retaliation reported",
            },
            {"reference": "WO-9", "incident_date": "2027-02-20"},
            {
                "reference": "WO-9",
                "incident_state": "occurred",
                "incident_date": "2027-01-15",
                "incident_description": "retaliation reported",
                "incident_action": "reversed",
            },
            {"reference": " wo-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.workers_organizations_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/workers-organizations",
            {"reference": ["WO-1"]},
            None,
        )
        self.assertEqual(status, 403)
        self.assertEqual(self.store.workers_organizations_totals(self.cid)["standing"], 0)


if __name__ == "__main__":
    unittest.main()
