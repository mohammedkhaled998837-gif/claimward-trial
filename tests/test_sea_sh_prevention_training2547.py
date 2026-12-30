"""SEA/SH prevention training register (SPD Appendix B(i)(iv)).

Hand figures: SP-1 events 2, Code of Conduct workers in
period 40, past 110, held; SP-2 1/25/70 held; SP-3 0/0/12
not_yet; SP-4 3/55/165 held; SP-5 1/18/88 held. Standing
5, held 4, not_yet 1, events 7, workers in period 138.
Past counts are cumulative per record, never summed.
Cancel SP-5: standing 4, held 3, events 6, workers 120;
restore back. Correct SP-3 to held 1/14/26: held 5,
not_yet 0, events 8, workers 152, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class SeaShPreventionTraining2547Test(unittest.TestCase):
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
            "reference": ["SP-1"],
            "reporting_period": ["2027-02"],
            "prevention_events": ["2"],
            "event_dates": ["2027-02-03, 2027-02-17"],
            "workers_in_period": ["40"],
            "workers_in_past": ["110"],
            "training_state": ["held"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/sea-sh-prevention-training", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="SP-2",
                prevention_events="1",
                event_dates="2027-02-10",
                workers_in_period="25",
                workers_in_past="70",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="SP-3",
                prevention_events="0",
                event_dates="",
                workers_in_period="0",
                workers_in_past="12",
                training_state="not_yet",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="SP-4",
                prevention_events="3",
                event_dates="2027-02-02, 2027-02-16, 2027-02-23",
                workers_in_period="55",
                workers_in_past="165",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="SP-5",
                prevention_events="1",
                event_dates="2027-02-24",
                workers_in_period="18",
                workers_in_past="88",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/sea-sh-prevention-training")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.sea_sh_prevention_training_totals(self.cid)
        return (t["standing"], t["held"], t["not_yet"], t["prevention_events"], t["workers_in_period"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1, 7, 138))
        body = self.page()
        self.assertIn("Appendix B(i)(iv)", body)
        self.assertIn("Code of Conduct for Contractor", body)
        self.assertIn("SEA/SH prevention training not yet held", body)
        rows = {r["reference"]: r for r in self.store.list_sea_sh_prevention_training(self.cid)}
        status, *_ = self.post(
            f"/sea-sh-prevention-training/{rows['SP-5']['id']}/cancel", {"reason": ["duplicate entry"]}
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1, 6, 120))
        status, *_ = self.post(
            f"/sea-sh-prevention-training/{rows['SP-5']['id']}/restore", {"reason": ["entry stands"]}
        )
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/sea-sh-prevention-training/{rows['SP-3']['id']}/correct",
            {
                "prevention_events": ["1"],
                "event_dates": ["2027-02-25"],
                "workers_in_period": ["14"],
                "workers_in_past": ["26"],
                "training_state": ["held"],
                "reason": ["first prevention event held"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 5, 0, 8, 152))
        row = self.store.get_sea_sh_prevention_training(rows["SP-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "SP-9", "reporting_period": ""},
            {"reference": "SP-9", "prevention_events": ""},
            {"reference": "SP-9", "prevention_events": "-1"},
            {"reference": "SP-9", "prevention_events": "1.5"},
            {"reference": "SP-9", "prevention_events": "0"},
            {"reference": "SP-9", "event_dates": ""},
            {"reference": "SP-9", "event_dates": "2027-02-30"},
            {"reference": "SP-9", "workers_in_period": ""},
            {"reference": "SP-9", "workers_in_period": "-2"},
            {"reference": "SP-9", "workers_in_past": ""},
            {"reference": "SP-9", "workers_in_past": "2.5"},
            {"reference": "SP-9", "training_state": ""},
            {"reference": "SP-9", "training_state": "assumed"},
            {
                "reference": "SP-9",
                "training_state": "not_yet",
                "prevention_events": "1",
                "event_dates": "",
                "workers_in_period": "0",
            },
            {
                "reference": "SP-9",
                "training_state": "not_yet",
                "prevention_events": "0",
                "workers_in_period": "0",
            },
            {
                "reference": "SP-9",
                "training_state": "not_yet",
                "prevention_events": "0",
                "event_dates": "",
                "workers_in_period": "5",
            },
            {"reference": " sp-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.sea_sh_prevention_training_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/sea-sh-prevention-training",
            {"reference": ["SP-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
