"""Award rejection register (SPD Appendix A 2.2(b)).

Hand figures: AR-1..AR-5, rejected AR-1,2,3,4 (4),
not_rejected AR-5 (1). Standing 5, rejected 4,
not_rejected 1. Cancel AR-5: 4/4/0; restore back.
Correct AR-3 to not_rejected: 5/3/2, history keeps
rejected.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class AwardRejections2756Test(unittest.TestCase):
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
            "reference": ["AR-1"],
            "recommended_party": ["Nile Builders Ltd"],
            "determination_date": ["2027-02-10"],
            "practice": ["corrupt"],
            "actor_kind": ["agent"],
            "engagement": ["indirect"],
            "outcome": ["rejected"],
            "rejection_details": ["proposal for award rejected by the Bank 2027-02-10"],
            "not_rejected_basis": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/award-rejections", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="AR-2",
                recommended_party="Delta Works Co",
                practice="fraudulent",
                actor_kind="firm",
                engagement="direct",
                rejection_details="misrepresented turnover in bid; proposal rejected",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="AR-3",
                recommended_party="Sahara Roads JV",
                practice="collusive",
                actor_kind="sub_contractor",
                engagement="direct",
                rejection_details="bid rotation arrangement determined; proposal rejected",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="AR-4",
                recommended_party="Canal Plant Hire",
                practice="obstructive",
                actor_kind="employee",
                engagement="indirect",
                rejection_details="evidence concealed from investigators; proposal rejected",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="AR-5",
                recommended_party="Oasis Water Ltd",
                practice="coercive",
                actor_kind="supplier",
                engagement="direct",
                outcome="not_rejected",
                rejection_details="",
                not_rejected_basis="no engagement determined; allegation not substantiated",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/award-rejections")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.award_rejections_totals(self.cid)
        return (t["standing"], t["rejected"], t["not_rejected"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1))
        body = self.page()
        self.assertIn("Appendix A 2.2(b)", body)
        self.assertIn("not rejected against Appendix A 2.2(b)", body)
        rows = {r["reference"]: r for r in self.store.list_award_rejections(self.cid)}
        status, *_ = self.post(
            f"/award-rejections/{rows['AR-5']['id']}/cancel",
            {"reason": ["duplicate entry"]},
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 4, 0))
        status, *_ = self.post(
            f"/award-rejections/{rows['AR-5']['id']}/restore",
            {"reason": ["entry stands"]},
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (5, 4, 1))
        status, _, payload, _ = self.post(
            f"/award-rejections/{rows['AR-3']['id']}/correct",
            {
                "recommended_party": ["Sahara Roads JV"],
                "determination_date": ["2027-02-10"],
                "practice": ["collusive"],
                "actor_kind": ["sub_contractor"],
                "engagement": ["direct"],
                "outcome": ["not_rejected"],
                "rejection_details": [""],
                "not_rejected_basis": ["arrangement shown to be a disclosed joint venture"],
                "reason": ["determination revised on further evidence"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 3, 2))
        row = self.store.get_award_rejections(rows["AR-3"]["id"])
        self.assertIn("rejected", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "AR-9", "recommended_party": ""},
            {"reference": "AR-9", "determination_date": ""},
            {"reference": "AR-9", "practice": ""},
            {"reference": "AR-9", "practice": "assumed"},
            {"reference": "AR-9", "actor_kind": ""},
            {"reference": "AR-9", "engagement": "maybe"},
            {"reference": "AR-9", "outcome": ""},
            {"reference": "AR-9", "rejection_details": ""},
            {"reference": "AR-9", "not_rejected_basis": "crossed text"},
            {
                "reference": "AR-9",
                "outcome": "not_rejected",
                "rejection_details": "",
                "not_rejected_basis": "",
            },
            {
                "reference": "AR-9",
                "outcome": "not_rejected",
                "not_rejected_basis": "basis typed",
            },
            {"reference": " ar-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.award_rejections_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/award-rejections",
            {"reference": ["AR-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
