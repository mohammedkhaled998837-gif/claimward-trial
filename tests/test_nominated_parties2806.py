"""Nominated-party basis register (Appendix A footnote 2).

Hand figures: NP-1..NP-5, bidder-included NP-1,2,3 (3),
borrower-appointed NP-4,5 (2), standing 5. Cancel NP-5:
4/3/1, restore back. Correct NP-3 to borrower-appointed:
5/2/3, history keeps bidder_included.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class NominatedParties2806Test(unittest.TestCase):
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
            "reference": ["NP-1"],
            "recorded_on": ["2027-03-04"],
            "party": ["Steelworks Ltd"],
            "party_kind": ["subcontractor"],
            "basis": ["bidder_included"],
            "included_in": ["bid"],
            "experience_details": ["critical steel erection know-how"],
            "qualification_requirement": ["similar steel works experience"],
            "appointment_details": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/nominated-parties", form)

    def appointed(self, reference, party_kind="consultant"):
        return self.create(
            reference=reference,
            party_kind=party_kind,
            basis="borrower_appointed",
            included_in="",
            experience_details="",
            qualification_requirement="",
            appointment_details="appointed by the Borrower in the contract data",
        )

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(reference="NP-2", party_kind="manufacturer", included_in="prequalification_application")[0],
            303,
        )
        self.assertEqual(self.create(reference="NP-3", party_kind="supplier")[0], 303)
        self.assertEqual(self.appointed("NP-4")[0], 303)
        self.assertEqual(self.appointed("NP-5", party_kind="service_provider")[0], 303)

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/nominated-parties")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.nominated_party_totals(self.cid)
        return (t["standing"], t["bidder_included"], t["borrower_appointed"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 3, 2))
        body = self.page()
        self.assertIn("footnote 2", body)
        self.assertIn("nominated", body)
        rows = {r["reference"]: r for r in self.store.list_nominated_parties(self.cid)}
        status, *_ = self.post(f"/nominated-parties/{rows['NP-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1))
        status, *_ = self.post(f"/nominated-parties/{rows['NP-5']['id']}/restore", {"reason": ["not a duplicate"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (5, 3, 2))
        status, *_ = self.post(
            f"/nominated-parties/{rows['NP-3']['id']}/correct",
            {
                "recorded_on": ["2027-03-04"],
                "party": ["Steelworks Ltd"],
                "party_kind": ["supplier"],
                "basis": ["borrower_appointed"],
                "included_in": [""],
                "experience_details": [""],
                "qualification_requirement": [""],
                "appointment_details": ["Borrower appointment letter on file"],
                "reason": ["appointment letter received"],
            },
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (5, 2, 3))
        row = self.store.get_nominated_party(rows["NP-3"]["id"])
        self.assertIn("bidder_included", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "np-1"},  # duplicate identity
            {"reference": "NP-9", "party_kind": ""},
            {"reference": "NP-9", "party_kind": "contractor"},
            {"reference": "NP-9", "basis": ""},
            {"reference": "NP-9", "basis": "chosen"},
            {"reference": "NP-9", "included_in": ""},
            {"reference": "NP-9", "included_in": "letter"},
            {"reference": "NP-9", "experience_details": ""},
            {"reference": "NP-9", "qualification_requirement": ""},
            {"reference": "NP-9", "appointment_details": "appointed"},  # crossed
            {  # borrower basis with bidder fields crossed
                "reference": "NP-9",
                "basis": "borrower_appointed",
                "appointment_details": "appointed by Borrower",
            },
            {
                "reference": "NP-9",
                "basis": "borrower_appointed",
                "included_in": "",
                "experience_details": "",
                "qualification_requirement": "",
                "appointment_details": "",
            },
            {"reference": "NP-9", "recorded_on": ""},
            {"reference": "NP-9", "party": ""},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.totals(), (1, 1, 0))
        status, *_ = self.app.handle("POST", f"/contracts/{self.cid}/nominated-parties", {"reference": ["NP-8"]}, None)
        self.assertEqual(status, 403)
        self.assertEqual(self.totals(), (1, 1, 0))

    def test_archived_contract_refuses(self):
        self.seed()
        rows = {r["reference"]: r for r in self.store.list_nominated_parties(self.cid)}
        status, *_ = self.post(
            f"/contracts/{self.cid}/archive",
            {"archived": ["1"], "reason": ["works complete"]},
        )
        self.assertEqual(status, 303)
        status, *_ = self.create(reference="NP-7")
        self.assertEqual(status, 400)
        status, *_ = self.post(f"/nominated-parties/{rows['NP-1']['id']}/cancel", {"reason": ["x"]})
        self.assertEqual(status, 400)
        self.assertEqual(self.totals(), (5, 3, 2))


if __name__ == "__main__":
    unittest.main()
