"""Variation rate build-up: labour/material/plant components.

Hand calculation (sheet 2945): VR-1 new_rates, 40 m3 at quoted
1850 EGP. Labour gang 0.5x900=450, material cement 0.35x2400=840,
plant mixer 0.25x1600=400; build-up rate 1690, difference 160,
value at build-up 67,600 vs quoted 74,000. Correct labour rate to
1000 -> build-up 1740, difference 110. Cancel plant -> 1340,
restore -> 1740. Refusals named, nothing stored.
"""

import unittest
from decimal import Decimal
from typing import Any, cast

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal


class VoBuildupTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        self.ok(
            f"/contracts/{self.cid}/variation-rates",
            {
                "reference": ["VR-1"],
                "variation": ["VO-01 extra concrete"],
                "basis_state": ["new_rates"],
                "cause": ["nature_timing_not_correspond"],
                "quotation_reference": ["Q-9"],
                "quantity": ["40"],
                "unit": ["m3"],
                "rate": ["1850"],
                "currency": ["EGP"],
            },
        )
        self.entry = self.store.list_variation_rates(self.cid)[0]

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path: str, form: dict[str, Any] | None = None) -> Any:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form)

    def ok(self, path: str, form: dict[str, Any] | None = None) -> str:
        status, _, payload, _ = self.post(path, form)
        self.assertIn(status, (200, 303), payload.decode())
        return cast(str, payload.decode())

    def refused(self, path: str, form: dict[str, Any], needle: str) -> None:
        status, _, payload, _ = self.post(path, form)
        self.assertEqual(status, 400, payload.decode())
        self.assertIn(needle, payload.decode())

    def add(self, kind: str, desc: str, qty: str, unit: str, rate: str) -> None:
        self.ok(
            f"/variation-rates/{self.entry['id']}/components",
            {
                "kind": [kind],
                "description": [desc],
                "quantity_per_unit": [qty],
                "unit": [unit],
                "unit_rate": [rate],
            },
        )

    def component(self, desc: str) -> dict[str, Any]:
        return next(c for c in self.store.list_rate_components(self.entry["id"]) if c["description"] == desc)

    def test_buildup_hand_calc(self) -> None:
        self.add("labour", "gang", "0.5", "day", "900")
        self.add("material", "cement", "0.35", "t", "2400")
        self.add("plant", "mixer", "0.25", "day", "1600")
        totals = self.store.rate_buildup_totals(self.entry["id"])
        self.assertEqual(totals["by_kind"]["labour"], D("450"))
        self.assertEqual(totals["by_kind"]["material"], D("840"))
        self.assertEqual(totals["by_kind"]["plant"], D("400"))
        self.assertEqual(totals["buildup_rate"], D("1690"))
        self.assertEqual(totals["quoted_rate"], D("1850"))
        self.assertEqual(totals["difference"], D("160"))
        self.assertEqual(totals["value_at_buildup"], D("67600"))
        self.assertEqual(totals["quoted_value"], D("74000"))

        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/variation-rates", {})
        self.assertEqual(status, 200)
        self.assertIn("1690", payload.decode())
        self.assertIn("160", payload.decode())

        labour = self.component("gang")
        self.ok(
            f"/rate-components/{labour['id']}/correct",
            {
                "kind": ["labour"],
                "description": ["gang"],
                "quantity_per_unit": ["0.5"],
                "unit": ["day"],
                "unit_rate": ["1000"],
                "reason": ["agreed gang rate"],
            },
        )
        totals = self.store.rate_buildup_totals(self.entry["id"])
        self.assertEqual(totals["buildup_rate"], D("1740"))
        self.assertEqual(totals["difference"], D("110"))

        plant = self.component("mixer")
        self.ok(f"/rate-components/{plant['id']}/cancel", {"reason": ["own mixer"]})
        self.assertEqual(self.store.rate_buildup_totals(self.entry["id"])["buildup_rate"], D("1340"))
        self.ok(f"/rate-components/{plant['id']}/restore", {"reason": ["hired after all"]})
        self.assertEqual(self.store.rate_buildup_totals(self.entry["id"])["buildup_rate"], D("1740"))

        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/variation-rates/buildup.csv", {})
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode()
        self.assertIn("VR-1", text)
        self.assertIn("cement", text)
        self.assertIn("1740", text)

    def test_refusals_store_nothing(self) -> None:
        path = f"/variation-rates/{self.entry['id']}/components"
        base = {
            "kind": ["labour"],
            "description": ["gang"],
            "quantity_per_unit": ["0.5"],
            "unit": ["day"],
            "unit_rate": ["900"],
        }
        for change, needle in (
            ({"quantity_per_unit": [""]}, "quantity_per_unit"),
            ({"quantity_per_unit": ["0"]}, "quantity_per_unit"),
            ({"unit_rate": ["-5"]}, "unit_rate"),
            ({"kind": ["overhead"]}, "kind"),
            ({"description": [""]}, "description"),
        ):
            self.refused(path, {**base, **change}, needle)
        self.assertEqual(self.store.list_rate_components(self.entry["id"]), [])

        self.add("labour", "gang", "0.5", "day", "900")
        self.refused(path, base, "gang")
        self.assertEqual(len(self.store.list_rate_components(self.entry["id"])), 1)

        self.ok(f"/variation-rates/{self.entry['id']}/cancel", {"reason": ["withdrawn"]})
        self.refused(
            path,
            {**base, "description": ["other"]},
            "cancelled",
        )
        self.assertEqual(len(self.store.list_rate_components(self.entry["id"])), 1)


if __name__ == "__main__":
    unittest.main()
