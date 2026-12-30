"""Area permits and consents register (SPD Appendix B(d)(ii)).

Hand figures: AP-1 issued+submitted, AP-2 issued, AP-3
not_issued, AP-4 not_issued, AP-5 issued+submitted. Standing
5, issued 3, not_issued 2, submitted 2. Cancel AP-5:
4/2/2/1, restore back. Correct AP-3 to issued: issued 4,
not_issued 1, history keeps not_issued.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class AreaPermits2447Test(unittest.TestCase):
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
            "reference": ["AP-1"],
            "area": ["North quarry"],
            "permit_required": ["quarrying permit"],
            "application_date": ["2027-01-05"],
            "area_status": ["working"],
            "issued_state": ["issued"],
            "issued_date": ["2027-02-01"],
            "submitted_date": ["2027-02-03"],
            "follow_up": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/area-permits", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="AP-2", area="Asphalt plant", submitted_date="")[0], 303)
        for ref, area in (("AP-3", "Batch plant"), ("AP-4", "South quarry")):
            self.assertEqual(
                self.create(
                    reference=ref,
                    area=area,
                    area_status="waiting for permits",
                    issued_state="not_issued",
                    issued_date="",
                    submitted_date="",
                    follow_up="chased the authority weekly",
                )[0],
                303,
            )
        self.assertEqual(self.create(reference="AP-5", area="Borrow area")[0], 303)

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/area-permits")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.area_permit_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["issued"], totals["not_issued"], totals["submitted"]),
            (5, 3, 2, 2),
        )
        page = self.page()
        self.assertIn("Appendix B(d)(ii)", page)
        self.assertIn("not yet submitted", page)
        rows = {r["reference"]: r for r in self.store.list_area_permits(self.cid)}
        status, _, payload, _ = self.post(f"/area-permits/{rows['AP-5']['id']}/cancel", {"reason": ["duplicate area"]})
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.area_permit_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["issued"], totals["not_issued"], totals["submitted"]),
            (4, 2, 2, 1),
        )
        status, _, payload, _ = self.post(
            f"/area-permits/{rows['AP-5']['id']}/restore", {"reason": ["area still used"]}
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(
            f"/area-permits/{rows['AP-3']['id']}/correct",
            {
                "issued_state": ["issued"],
                "issued_date": ["2027-03-01"],
                "submitted_date": [""],
                "follow_up": [""],
                "reason": ["permit arrived"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.area_permit_totals(self.cid)
        self.assertEqual((totals["issued"], totals["not_issued"]), (4, 1))
        row = self.store.get_area_permit(rows["AP-3"]["id"])
        self.assertIn("not_issued", row["history"])

    def test_refusals_store_nothing(self):
        bad = [
            {"issued_state": ""},
            {"issued_date": "2027-01-01"},  # before application
            {"submitted_date": "2027-01-15"},  # before issued
            {"follow_up": "chasing"},  # issued carries no follow-up
            {"issued_state": "not_issued", "follow_up": ""},
            {"issued_state": "not_issued", "follow_up": "chasing"},  # dates still set
            {"area": ""},
            {"application_date": "05/01/2027"},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.area_permit_totals(self.cid)["standing"], 0)
        self.assertEqual(self.create()[0], 303)
        status, _, payload, _ = self.create(reference=" ap-1 ")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.area_permit_totals(self.cid)["standing"], 1)

    def test_no_token_and_archived_refused(self):
        form = {"reference": ["AP-9"]}
        status, _, _, _ = self.app.handle("POST", f"/contracts/{self.cid}/area-permits", form, None)
        self.assertEqual(status, 403)
        self.assertEqual(self.create()[0], 303)
        row = self.store.list_area_permits(self.cid)[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/archive", {"archived": ["1"], "reason": ["done"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.create(reference="AP-2")[0], 400)
        self.assertEqual(self.post(f"/area-permits/{row['id']}/cancel", {"reason": ["x"]})[0], 400)
        self.assertEqual(len(self.store.list_area_permits(self.cid)), 1)


if __name__ == "__main__":
    unittest.main()
