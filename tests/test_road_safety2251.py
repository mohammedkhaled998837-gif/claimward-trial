"""Road safety register (SPD GCC 9.3).

Hand figures: RS-1 monitored no incident, RS-2 not yet monitored
none, RS-3 monitored incident resolved, RS-4 not yet monitored
accident unresolved, RS-5 monitored accident resolved. Standing
5, monitored 3, not yet 2, incidents 3, none 2, resolved 2,
unresolved 1. Cancel RS-4 -> standing 4, not yet 1, incidents 2,
unresolved 0; restore back. Correct RS-2 to monitored ->
monitored 4, not yet 1, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class RoadSafety2251Test(unittest.TestCase):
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
            "reference": ["RS-1"],
            "equipment": ["tipper trucks hauling spoil"],
            "road_place": ["public road past the school gate"],
            "third_parties": ["school children and market pedestrians"],
            "safety_measure": ["banksman at gate, 20 km/h limit, covered loads"],
            "effective_date": ["2027-03-01"],
            "monitoring_state": ["monitored"],
            "monitoring_date": ["2027-03-15"],
            "monitoring_findings": ["no near misses logged, speed checks clean"],
            "incident_state": ["none"],
            "incident_form": [""],
            "incident_date": [""],
            "incident_description": [""],
            "resolution_state": [""],
            "resolution_date": [""],
            "resolution_measure": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/road-safety", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/road-safety/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def build(self):
        rows = (
            {},
            {
                "reference": ["RS-2"],
                "equipment": ["water bowser"],
                "monitoring_state": ["not_yet"],
                "monitoring_date": [""],
                "monitoring_findings": [""],
            },
            {
                "reference": ["RS-3"],
                "equipment": ["low-loader delivering excavator"],
                "incident_state": ["occurred"],
                "incident_form": ["incident"],
                "incident_date": ["2027-03-10"],
                "incident_description": ["load shifted, debris on carriageway, nobody hurt"],
                "resolution_state": ["implemented"],
                "resolution_date": ["2027-03-12"],
                "resolution_measure": ["extra lashings and escort vehicle on every move"],
            },
            {
                "reference": ["RS-4"],
                "equipment": ["concrete mixer trucks"],
                "monitoring_state": ["not_yet"],
                "monitoring_date": [""],
                "monitoring_findings": [""],
                "incident_state": ["occurred"],
                "incident_form": ["accident"],
                "incident_date": ["2027-03-20"],
                "incident_description": ["mixer clipped a cyclist, minor injury"],
                "resolution_state": ["not_yet"],
                "resolution_date": [""],
                "resolution_measure": [""],
            },
            {
                "reference": ["RS-5"],
                "equipment": ["mobile crane travelling between sites"],
                "incident_state": ["occurred"],
                "incident_form": ["accident"],
                "incident_date": ["2027-03-18"],
                "incident_description": ["mirror struck a parked car"],
                "resolution_state": ["implemented"],
                "resolution_date": ["2027-03-25"],
                "resolution_measure": ["route changed off the narrow street, spotter added"],
            },
        )
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def test_totals_cancel_restore_correct(self):
        self.build()
        totals = self.store.road_safety_totals(self.cid)
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["monitored"], 3)
        self.assertEqual(totals["not_yet"], 2)
        self.assertEqual(totals["incidents"], 3)
        self.assertEqual(totals["none"], 2)
        self.assertEqual(totals["resolved"], 2)
        self.assertEqual(totals["unresolved"], 1)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/road-safety")
        self.assertEqual(status, 200)
        self.assertIn("GCC 9.3", payload.decode())
        rs4 = [r for r in self.store.list_road_safety(self.cid) if r["reference"] == "RS-4"][0]
        status, _, payload, _ = self.act(rs4["id"], "cancel", reason="duplicate of insurer file")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.road_safety_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["not_yet"], totals["incidents"], totals["unresolved"]),
            (4, 1, 2, 0),
        )
        status, _, payload, _ = self.act(rs4["id"], "restore", reason="insurer file is separate")
        self.assertEqual(status, 303, payload.decode())
        rs2 = [r for r in self.store.list_road_safety(self.cid) if r["reference"] == "RS-2"][0]
        status, _, payload, _ = self.act(
            rs2["id"],
            "correct",
            monitoring_state="monitored",
            monitoring_date="2027-04-01",
            monitoring_findings="first monitoring round clean",
            resolution_state="",
            resolution_date="",
            resolution_measure="",
            reason="monitoring completed",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.road_safety_totals(self.cid)
        self.assertEqual((totals["monitored"], totals["not_yet"]), (4, 1))
        row = self.store.get_road_safety(rs2["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        occurred = {
            "incident_state": ["occurred"],
            "incident_form": ["incident"],
            "incident_date": ["2027-03-10"],
            "incident_description": ["x"],
            "resolution_state": ["not_yet"],
            "resolution_date": [""],
            "resolution_measure": [""],
        }
        cases = (
            {"reference": [""]},
            {"equipment": [""]},
            {"road_place": [""]},
            {"third_parties": [""]},
            {"safety_measure": [""]},
            {"effective_date": [""]},
            {"effective_date": ["01/03/2027"]},
            {"monitoring_state": [""]},
            {"monitoring_date": [""]},
            {"monitoring_findings": [""]},
            {"monitoring_date": ["2027-02-01"]},
            {"incident_state": [""]},
            {"incident_form": ["incident"]},
            {**occurred, "incident_form": [""]},
            {**occurred, "incident_form": ["near_miss"]},
            {**occurred, "incident_date": ["2027-02-01"]},
            {**occurred, "resolution_state": [""]},
            {**occurred, "resolution_measure": ["y"]},
            {
                **occurred,
                "resolution_state": ["implemented"],
                "resolution_date": ["2027-03-05"],
                "resolution_measure": ["y"],
            },
        )
        for over in cases:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.road_safety_totals(self.cid)["standing"], 0)
        status, _, payload, _ = self.create()
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.create(reference=[" rs-1 "])
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.road_safety_totals(self.cid)["standing"], 1)

    def test_contract_page_links_register(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}")
        self.assertEqual(status, 200)
        self.assertIn(f"/contracts/{self.cid}/road-safety", payload.decode())


if __name__ == "__main__":
    unittest.main()
