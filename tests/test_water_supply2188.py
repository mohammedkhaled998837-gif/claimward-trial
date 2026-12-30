"""Supply of water register (SPD GCC 9.4.9).

Hand figures: WS-1 drinking provided 500 L/day, WS-2 other
provided 2000 L/day, WS-3 drinking not yet, WS-4 other provided
300 L/day. Standing 4, provided 3, not yet 1, drinking 2,
other 2, provided quantity 2800 L/day. Cancel WS-4 -> 3/2/1
and 2500; restore back. Correct WS-3 to provided 150 ->
provided 4, not yet 0, quantity 2950, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class WaterSupply2188Test(unittest.TestCase):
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
            "reference": ["WS-1"],
            "kind": ["drinking"],
            "source": ["municipal mains to site tank"],
            "place": ["welfare compound taps"],
            "local_conditions": ["dry season, mains pressure low at midday"],
            "supply_state": ["provided"],
            "provided_date": ["2027-03-01"],
            "quantity": ["500"],
            "unit": ["L/day"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/water-supply", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/water-supply/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def build(self):
        rows = (
            {},
            {
                "reference": ["WS-2"],
                "kind": ["other"],
                "source": ["borehole with header tank"],
                "place": ["curing and washdown points"],
                "quantity": ["2000"],
            },
            {
                "reference": ["WS-3"],
                "kind": ["drinking"],
                "source": ["bottled water delivery"],
                "place": ["tower crane cab and rest areas"],
                "supply_state": ["not_yet"],
                "provided_date": [""],
                "quantity": [""],
                "unit": [""],
            },
            {
                "reference": ["WS-4"],
                "kind": ["other"],
                "source": ["tanker top-up"],
                "place": ["dust suppression bowser"],
                "quantity": ["300"],
            },
        )
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def test_totals_cancel_restore_correct(self):
        self.build()
        totals = self.store.water_supply_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["provided"], 3)
        self.assertEqual(totals["not_yet"], 1)
        self.assertEqual(totals["drinking"], 2)
        self.assertEqual(totals["other"], 2)
        self.assertEqual(totals["quantity_by_unit"], {"L/day": "2800"})
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/water-supply")
        self.assertEqual(status, 200)
        self.assertIn("not yet provided", payload.decode())
        ws4 = [r for r in self.store.list_water_supply(self.cid) if r["reference"] == "WS-4"][0]
        status, _, payload, _ = self.act(ws4["id"], "cancel", reason="tanker contract ended")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.water_supply_totals(self.cid)
        self.assertEqual((totals["standing"], totals["provided"], totals["not_yet"]), (3, 2, 1))
        self.assertEqual(totals["quantity_by_unit"], {"L/day": "2500"})
        status, _, payload, _ = self.act(ws4["id"], "restore", reason="tanker back on site")
        self.assertEqual(status, 303, payload.decode())
        ws3 = [r for r in self.store.list_water_supply(self.cid) if r["reference"] == "WS-3"][0]
        status, _, payload, _ = self.act(
            ws3["id"],
            "correct",
            supply_state="provided",
            provided_date="2027-03-10",
            quantity="150",
            unit="L/day",
            reason="first bottled delivery arrived",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.water_supply_totals(self.cid)
        self.assertEqual((totals["provided"], totals["not_yet"]), (4, 0))
        self.assertEqual(totals["quantity_by_unit"], {"L/day": "2950"})
        row = self.store.get_water_supply(ws3["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        cases = (
            {"reference": [""]},
            {"kind": [""]},
            {"kind": ["potable"]},
            {"source": [""]},
            {"place": [""]},
            {"local_conditions": [""]},
            {"supply_state": [""]},
            {"provided_date": [""]},
            {"quantity": [""]},
            {"unit": [""]},
            {"quantity": ["0"]},
            {"quantity": ["-5"]},
            {"quantity": ["abc"]},
            {"supply_state": ["not_yet"]},
        )
        for over in cases:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.water_supply_totals(self.cid)["standing"], 0)
        status, _, payload, _ = self.create()
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.create(reference=[" ws-1 "])
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.water_supply_totals(self.cid)["standing"], 1)

    def test_contract_page_links_register(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}")
        self.assertEqual(status, 200)
        self.assertIn(f"/contracts/{self.cid}/water-supply", payload.decode())


if __name__ == "__main__":
    unittest.main()
