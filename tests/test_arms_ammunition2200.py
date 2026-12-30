"""Arms and ammunition register (SPD GCC 9.4.12).

Hand figures: AA-1 arms give reviewed none; AA-2 ammunition
barter not_yet occurred; AA-3 arms dispose reviewed none;
AA-4 ammunition allow_personnel not_yet none; AA-5 arms barter
reviewed occurred. Standing 5, arms 3, ammunition 2, reviewed 3,
not yet 2, none 3, occurred 2. Cancel AA-4: standing 4,
ammunition 1, not yet 1, none 2; restore back. Correct AA-2 to
reviewed: reviewed 4, not yet 1, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ArmsAmmunition2200Test(unittest.TestCase):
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
            "reference": ["AA-1"],
            "item_kind": ["arms"],
            "act": ["give"],
            "actor_group": ["contractor personnel"],
            "place": ["site gate"],
            "control_measure": ["gate search and toolbox talk on the prohibition"],
            "effective_date": ["2027-02-01"],
            "review_state": ["reviewed"],
            "review_date": ["2027-03-01"],
            "review_outcome": ["no arms found on site"],
            "incident_state": ["none"],
            "incident_date": [""],
            "incident_description": [""],
            "incident_action": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/arms-ammunition", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="AA-2",
                item_kind="ammunition",
                act="barter",
                review_state="not_yet",
                review_date="",
                review_outcome="",
                incident_state="occurred",
                incident_date="2027-02-20",
                incident_description="rounds offered in exchange at the gate",
                incident_action="refused entry and reported to the Project Manager",
            )[0],
            303,
        )
        self.assertEqual(self.create(reference="AA-3", act="dispose")[0], 303)
        self.assertEqual(
            self.create(
                reference="AA-4",
                item_kind="ammunition",
                act="allow_personnel",
                review_state="not_yet",
                review_date="",
                review_outcome="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="AA-5",
                act="barter",
                incident_state="occurred",
                incident_date="2027-02-25",
                incident_description="rifle offered for barter by a visitor",
                incident_action="visitor turned away and incident logged",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/arms-ammunition")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.arms_ammunition_totals(self.cid)
        self.assertEqual(
            (
                totals["standing"],
                totals["arms"],
                totals["ammunition"],
                totals["reviewed"],
                totals["not_yet"],
                totals["none"],
                totals["occurred"],
            ),
            (5, 3, 2, 3, 2, 3, 2),
        )
        body = self.page()
        self.assertIn("not yet reviewed", body)
        self.assertIn("GCC 9.4.12", body)
        rows = {r["reference"]: r for r in self.store.list_arms_ammunition(self.cid)}
        status, *_ = self.post(f"/arms-ammunition/{rows['AA-4']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        totals = self.store.arms_ammunition_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["ammunition"], totals["not_yet"], totals["none"]),
            (4, 1, 1, 2),
        )
        status, *_ = self.post(f"/arms-ammunition/{rows['AA-4']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/arms-ammunition/{rows['AA-2']['id']}/correct",
            {
                "review_state": ["reviewed"],
                "review_date": ["2027-03-05"],
                "review_outcome": ["gate log checked, no further offers"],
                "reason": ["monthly review done"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.arms_ammunition_totals(self.cid)
        self.assertEqual((totals["reviewed"], totals["not_yet"]), (4, 1))
        row = self.store.get_arms_ammunition(rows["AA-2"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "AA-9", "item_kind": ""},
            {"reference": "AA-9", "item_kind": "explosives"},
            {"reference": "AA-9", "act": ""},
            {"reference": "AA-9", "act": "sell"},
            {"reference": "AA-9", "actor_group": ""},
            {"reference": "AA-9", "place": ""},
            {"reference": "AA-9", "control_measure": ""},
            {"reference": "AA-9", "review_state": ""},
            {"reference": "AA-9", "review_date": ""},
            {"reference": "AA-9", "review_outcome": ""},
            {"reference": "AA-9", "review_state": "not_yet", "review_outcome": ""},
            {"reference": "AA-9", "review_date": "2027-01-01"},
            {"reference": "AA-9", "incident_state": ""},
            {"reference": "AA-9", "incident_state": "occurred"},
            {
                "reference": "AA-9",
                "incident_state": "occurred",
                "incident_date": "2027-02-20",
                "incident_description": "offered at gate",
            },
            {"reference": "AA-9", "incident_date": "2027-02-20"},
            {
                "reference": "AA-9",
                "incident_state": "occurred",
                "incident_date": "2027-01-15",
                "incident_description": "offered at gate",
                "incident_action": "turned away",
            },
            {"reference": " aa-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.arms_ammunition_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/arms-ammunition",
            {"reference": ["AA-1"]},
            None,
        )
        self.assertEqual(status, 403)
        self.assertEqual(self.store.arms_ammunition_totals(self.cid)["standing"], 0)


if __name__ == "__main__":
    unittest.main()
