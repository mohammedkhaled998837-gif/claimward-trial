"""The contractor week, findable from the contract page.

Hand calculation (before the program is asked): contract 300,000.
Materials 25 delivered, 5 installed, unit 800, contract 60% ->
on site 20, claim value 20 x 800 x 60% = 9,600.00.
Diary labor 6 x 8h idle 4 -> 48 gross / 44 productive; equipment
2 x 8h idle 2 -> 16 / 14.
RFI due 2027-02-03 blocks A; at 2027-02-04 overdue = 1.
Cost actual 70,000 + to complete 190,000 = 260,000 final, margin
40,000, commitments 30,000+20,000+10,000 = 60,000, remaining
300,000, headroom 240,000.
Purchase 50 x 400 = 20,000; 30 received and invoiced at 400 ->
payable 12,000, still to deliver 20, due 2027-02-05 + 10
user-entered terms days = 2027-02-15.
"""

import re
import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


def ordered_links(html: str) -> list[tuple[str, str]]:
    return [
        (href, re.sub(r"<[^>]+>", "", text).strip())
        for href, text in re.findall(r"<a href='([^']+)'>(.*?)</a>", html, re.S)
    ]


class WeekNavTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def ok(self, path, form=None, files=None):
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def get(self, path) -> str:
        status, _, payload, _ = self.app.handle("GET", path)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_five_named_both_languages_monthly_ones_first(self) -> None:
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview_id]})

        five = [
            (f"/contracts/{cid}/materials", "Materials on site", "Materials on site"),
            (f"/contracts/{cid}/site-diary", "Site diary", "Site diary"),
            (
                f"/contracts/{cid}/temporary-works",
                "RFI, submittals, drawing revisions &amp; temporary works",
                "drawing revisions",
            ),
            (f"/contracts/{cid}/cash-flow-forecasts", "Cost to complete &amp; cash flow forecasts", "Cost to complete"),
            (f"/contracts/{cid}/purchase-orders", "Purchases (purchase orders)", "purchase orders"),
        ]
        links = ordered_links(self.get(f"/contracts/{cid}"))
        hrefs = [href for href, _ in links]
        # Contract page order: position first, then the ten monthly
        # links (materials, purchase orders, site diary among them),
        # the rest in closed named groups.  All five stay findable
        # and named exactly.
        positions = [hrefs.index(href) for href, _, _ in five]
        monthly = [positions[0], positions[1], positions[4]]
        self.assertLess(max(monthly), 15, "monthly five buried past the monthly links")
        for (href, exact_label, english), pos in zip(five, positions):
            label = links[pos][1]
            self.assertEqual(label, exact_label, f"{href} label is not {exact_label}")
            self.assertIn(english, label, f"{href} label does not name {english}")
            heading = re.search(r"<h1>(.*?)</h1>", self.get(href), re.S)
            self.assertIsNotNone(heading, href)
            assert heading is not None
            self.assertIn(english.split(" &")[0].lower(), heading.group(1).lower(), href)

        # One week entered through those screens, hand totals above.
        self.ok(
            five[0][0],
            {
                "reference": ["MAT-NAV"],
                "name": ["أسمنت Cement"],
                "boq_code": ["A"],
                "unit": ["t"],
                "delivered_qty": ["25"],
                "installed_qty": ["5"],
                "unit_value": ["800"],
                "contract_pct": ["60"],
                "recorded_on": ["2027-02-01"],
            },
        )
        self.ok(
            five[1][0],
            {
                "diary_date": ["2027-02-01"],
                "weather": ["clear"],
                "stopped_hours": ["0"],
                "work_done": ["excavation axis A"],
                "resources": ["labor|crew|6|8|4\nequipment|loader|2|8|2"],
            },
        )
        self.ok(
            five[2][0],
            {
                "reference": ["RFI-NAV"],
                "kind": ["rfi"],
                "submitted_date": ["2027-02-01"],
                "due_date": ["2027-02-03"],
                "revision": [""],
                "description": ["Formation level at grid A"],
                "third_party": ["not_required"],
                "blocked_items": ["A"],
            },
        )
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-NAV"],
                "as_of_date": ["2027-02-02"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["70000"],
                "cost_to_complete": ["190000"],
                "commitments_subcontract": ["30000"],
                "commitments_purchase": ["20000"],
                "commitments_other": ["10000"],
            },
        )
        self.ok(
            five[4][0],
            {
                "reference": ["PO-NAV"],
                "supplier": ["cement supplier"],
                "ordered_on": ["2027-02-02"],
                "payment_terms_days": ["10"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["cement"], "unit": ["t"], "qty_ordered": ["50"], "unit_price": ["400"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-NAV"], "delivered_on": ["2027-02-04"], f"qty_{line_id}": ["30"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-NAV"],
                "invoiced_on": ["2027-02-05"],
                f"qty_{line_id}": ["30"],
                f"price_{line_id}": ["400"],
            },
        )

        screens = {
            five[0][0]: ["9,600.00"],
            five[1][0]: [">48<", ">44<", ">16<", ">14<"],
            f"{five[2][0]}?as_of=2027-02-04": ["RFI-NAV", "overdue"],
            five[3][0]: ["260,000.00", "40,000.00", "60,000.00", "240,000.00"],
            five[4][0]: ["20,000.00", "12,000.00", "2027-02-15"],
        }
        for path, needles in screens.items():
            html = self.get(path)
            for needle in needles:
                self.assertIn(needle, html, f"{path} missing {needle}")


if __name__ == "__main__":
    unittest.main()
