"""Practice classification register (Appendix A 2.2(a)).

Hand figures: PC-1..PC-5, meets PC-1,2,3,4 (4),
does_not_meet PC-5 (1), standing 5. Cancel PC-5: 4/4/0,
restore back. Correct PC-3 to does_not_meet: 5/3/2,
history keeps meets_definition.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class PracticeClassifications2801Test(unittest.TestCase):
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
            "reference": ["PC-1"],
            "classified_on": ["2027-02-10"],
            "party": ["Supplier representative"],
            "conduct": ["offered cash to evaluator"],
            "practice": ["corrupt"],
            "obstructive_form": [""],
            "outcome": ["meets_definition"],
            "meets_basis": ["anything of value to influence improperly"],
            "not_meet_basis": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/practice-classifications", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="PC-2", practice="fraudulent", conduct="false delivery note")[0], 303)
        self.assertEqual(self.create(reference="PC-3", practice="collusive", conduct="bid rotation pact")[0], 303)
        self.assertEqual(
            self.create(
                reference="PC-4",
                practice="obstructive",
                obstructive_form="audit_impeding",
                conduct="records withheld from Bank auditors",
                meets_basis="impedes inspection/audit rights 2.2(e)",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="PC-5",
                practice="coercive",
                conduct="firm contract reminder letter",
                outcome="does_not_meet",
                meets_basis="",
                not_meet_basis="no harm or threat to influence improperly",
            )[0],
            303,
        )

    def totals(self):
        t = self.store.practice_classification_totals(self.cid)
        return (t["standing"], t["meets_definition"], t["does_not_meet"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/practice-classifications")
        self.assertEqual(status, 200, payload.decode())
        body = payload.decode()
        self.assertIn("Appendix A", body)
        self.assertIn("2.2(a)", body)
        self.assertIn("2.2(a)(v)(b)", body)
        rows = {r["reference"]: r for r in self.store.list_practice_classifications(self.cid)}
        status, *_ = self.post(
            f"/practice-classifications/{rows['PC-5']['id']}/cancel", {"reason": ["duplicate entry"]}
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 4, 0))
        status, *_ = self.post(f"/practice-classifications/{rows['PC-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/practice-classifications/{rows['PC-3']['id']}/correct",
            {
                "classified_on": ["2027-02-10"],
                "party": ["Supplier representative"],
                "conduct": ["joint venture disclosed in bid"],
                "practice": ["collusive"],
                "obstructive_form": [""],
                "outcome": ["does_not_meet"],
                "meets_basis": [""],
                "not_meet_basis": ["disclosed arrangement, no improper purpose"],
                "reason": ["documents reviewed"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 3, 2))
        row = self.store.get_practice_classification(rows["PC-3"]["id"])
        self.assertIn("meets_definition", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "PC-9", "classified_on": ""},
            {"reference": "PC-9", "party": ""},
            {"reference": "PC-9", "conduct": ""},
            {"reference": "PC-9", "practice": ""},
            {"reference": "PC-9", "practice": "rude"},
            {"reference": "PC-9", "obstructive_form": "audit_impeding"},
            {"reference": "PC-9", "practice": "obstructive", "obstructive_form": ""},
            {"reference": "PC-9", "practice": "obstructive", "obstructive_form": "other"},
            {"reference": "PC-9", "outcome": ""},
            {"reference": "PC-9", "outcome": "assumed"},
            {"reference": "PC-9", "meets_basis": ""},
            {"reference": "PC-9", "not_meet_basis": "typed on meets"},
            {
                "reference": "PC-9",
                "outcome": "does_not_meet",
                "meets_basis": "",
                "not_meet_basis": "",
            },
            {
                "reference": "PC-9",
                "outcome": "does_not_meet",
                "meets_basis": "meets anyway",
                "not_meet_basis": "no improper influence",
            },
            {"reference": " pc-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.practice_classification_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/practice-classifications",
            {"reference": ["PC-1"]},
            None,
        )
        self.assertEqual(status, 403)
