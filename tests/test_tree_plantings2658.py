"""Tree plantings register (SPD Appendix B(m)(vii)).

Hand figures: TP-1..TP-5, tree_planting TP-1,2,3 (40+25+10=75
trees), other_mitigation TP-4,5. Standing 5, planting 3,
other 2, trees 75. Cancel TP-5: 4/3/1/75; restore back.
Correct TP-3 to other_mitigation: 5/2/3/65, history keeps
tree_planting.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class TreePlantings2658Test(unittest.TestCase):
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
            "reference": ["TP-1"],
            "reporting_period": ["2027-02"],
            "location": ["north boundary"],
            "details": ["planted along boundary fence line"],
            "kind": ["tree_planting"],
            "species": ["acacia"],
            "trees_planted": ["40"],
            "mitigation_required": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/tree-plantings", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="TP-2",
                location="borrow pit edge",
                details="planted after topsoil respread",
                species="neem",
                trees_planted="25",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="TP-3",
                location="camp perimeter",
                details="shade planting at camp",
                species="moringa",
                trees_planted="10",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="TP-4",
                location="stream buffer",
                details="fenced buffer strip left uncut",
                kind="other_mitigation",
                species="",
                trees_planted="",
                mitigation_required="buffer strip protection required by C-ESMP",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="TP-5",
                location="spoil area",
                details="grass seeding on finished slope",
                kind="other_mitigation",
                species="",
                trees_planted="",
                mitigation_required="slope revegetation required by C-ESMP",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/tree-plantings")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.tree_plantings_totals(self.cid)
        return (t["standing"], t["tree_planting"], t["other_mitigation"], t["trees_planted"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 3, 2, 75))
        body = self.page()
        self.assertIn("Appendix B(m)(vii)", body)
        self.assertIn("other mitigation required against Appendix B(m)(vii)", body)
        rows = {r["reference"]: r for r in self.store.list_tree_plantings(self.cid)}
        status, *_ = self.post(f"/tree-plantings/{rows['TP-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1, 75))
        status, *_ = self.post(f"/tree-plantings/{rows['TP-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/tree-plantings/{rows['TP-3']['id']}/correct",
            {
                "location": ["camp perimeter"],
                "details": ["shade sails installed instead of planting"],
                "kind": ["other_mitigation"],
                "species": [""],
                "trees_planted": [""],
                "mitigation_required": ["shade provision required by C-ESMP"],
                "reason": ["planting replaced by shade sails"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 2, 3, 65))
        row = self.store.get_tree_plantings(rows["TP-3"]["id"])
        self.assertIn("tree_planting", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "TP-9", "reporting_period": ""},
            {"reference": "TP-9", "location": ""},
            {"reference": "TP-9", "details": ""},
            {"reference": "TP-9", "kind": ""},
            {"reference": "TP-9", "kind": "assumed"},
            {"reference": "TP-9", "species": ""},
            {"reference": "TP-9", "trees_planted": ""},
            {"reference": "TP-9", "trees_planted": "0"},
            {"reference": "TP-9", "trees_planted": "-3"},
            {"reference": "TP-9", "trees_planted": "2.5"},
            {"reference": "TP-9", "mitigation_required": "cross text"},
            {"reference": "TP-9", "kind": "other_mitigation"},
            {
                "reference": "TP-9",
                "kind": "other_mitigation",
                "species": "",
                "trees_planted": "5",
                "mitigation_required": "required thing",
            },
            {"reference": " tp-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.tree_plantings_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/tree-plantings",
            {"reference": ["TP-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
