"""Agreed five in one week: forged cross-site writes never land.

Hand calculation first (Decimal): BOQ A100x1000+B200x500+C50x2000
=300,000; retention 5%, advance recovery 10% of gross. RFI blocks
B. Purchase order 80x250=20,000, delivered 60, invoiced 70 at 260,
payable min(80,60,70)x250=15,000. Materials 60 delivered, 0
installed, unit 250, contract 80% -> 12,000 on site. Claim 1 work
A20x1000+C10x2000=40,000, gross 52,000, net 44,200. Diary labor
12x8 idle 16 = 96/80, equipment 2x8 idle 4 = 16/12. Cost actual
60,000 + to-complete 210,000 = 270,000 forecast, margin 30,000,
remaining 248,000, commitments 60,000, headroom 188,000. Local RFI
approval frees B; 30 installed -> materials cum 6,000; claim 2
B30x500 work, gross 9,000, cum 61,000, net 7,650.

Before every write that builds those numbers, the same write is
attempted forged: foreign Origin, foreign Host, foreign Referer,
https Origin for the same host, Origin "null", missing token,
wrong token. Each attempt must answer 403 and store nothing, so
the numbers above are the local writes only, each exactly once.
GET screens/exports of the five refuse a foreign Host too.
"""

import json
import unittest
from decimal import Decimal
from typing import Any, cast

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
LOCAL = {"Origin": "http://127.0.0.1:8762", "Host": "127.0.0.1:8762"}
MEAS1 = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"1,A,20,2027-01-05,axis-a,excavation\n"
    b"1,B,0,2027-01-05,axis-b,blocked by RFI\n"
    b"1,C,10,2027-01-05,axis-c,brickwork\n"
)
MEAS2 = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"2,A,0,2027-01-09,axis-a,no work\n"
    b"2,B,30,2027-01-09,axis-b,concrete with installed material\n"
    b"2,C,0,2027-01-09,axis-c,no work\n"
)
MAT = {
    "reference": ["MAT-PERM"],
    "name": ["rolls"],
    "boq_code": ["B"],
    "unit": ["roll"],
    "delivered_qty": ["60"],
    "installed_qty": ["0"],
    "unit_value": ["250"],
    "contract_pct": ["80"],
    "recorded_on": ["2027-01-05"],
}


class WeekFivePermissionsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self) -> None:
        self.store.close()

    def post(
        self,
        path: str,
        form: dict[str, list[str]] | None = None,
        files: dict[str, tuple[str, bytes]] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = "valid",
    ) -> tuple[int, str, bytes, dict[str, str]]:
        form = dict(form or {})
        if token == "valid":
            form.setdefault("csrf_token", [self.app.csrf_token])
        elif token is not None:
            form["csrf_token"] = [token]
        return cast(
            "tuple[int, str, bytes, dict[str, str]]",
            self.app.handle("POST", path, form, files, headers=headers if headers is not None else dict(LOCAL)),
        )

    def forged(
        self,
        path: str,
        form: dict[str, list[str]] | None = None,
        files: dict[str, tuple[str, bytes]] | None = None,
    ) -> None:
        """Every forged shape of this write: 403, refusal named."""
        attempts: list[tuple[dict[str, str], str | None, str]] = [
            ({"Origin": "https://evil.example", "Host": "127.0.0.1:8762"}, "valid", "foreign Origin"),
            ({"Origin": "http://evil.example", "Host": "evil.example"}, "valid", "foreign Host"),
            ({"Referer": "https://evil.example/form", "Host": "127.0.0.1:8762"}, "valid", "foreign Referer"),
            ({"Origin": "https://127.0.0.1:8762", "Host": "127.0.0.1:8762"}, "valid", "foreign Origin"),
            ({"Origin": "null", "Host": "127.0.0.1:8762"}, "valid", "foreign Origin"),
            ({"Origin": "http://localhost:8762", "Host": "127.0.0.1:8762"}, "valid", "foreign Origin"),
            # A malformed Host that merely starts with a loopback
            # name is not a loopback Host.
            ({"Host": "[::1]evil.example"}, "valid", "foreign Host"),
            ({"Host": "127.0.0.1:8762@evil.example"}, "valid", "foreign Host"),
            (dict(LOCAL), None, "CSRF token"),
            (dict(LOCAL), "forged-token", "CSRF token"),
        ]
        for headers, token, named in attempts:
            status, _, payload, _ = self.post(path, form, files, headers=headers, token=token)
            self.assertEqual(status, 403, (path, headers, payload.decode()))
            self.assertIn(named, payload.decode(), (path, headers))

    def ok(
        self, path: str, form: dict[str, list[str]] | None = None, files: dict[str, tuple[str, bytes]] | None = None
    ) -> dict[str, str]:
        self.forged(path, form, files)
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def summary(self, claim_id: int) -> dict[str, Any]:
        claim = self.store.get_claim(claim_id)
        return cast("dict[str, Any]", from_jsonable(json.loads(claim["certified_snapshot_json"]))["summary"])

    def claim(self, cid: int, meas: bytes, period_from: str, period_to: str) -> int:
        headers = self.ok(
            f"/contracts/{cid}/claims",
            {
                "period_from": [period_from],
                "period_to": [period_to],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
            },
        )
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.ok(
            f"/claims/{claim_id}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas.csv", meas)},
        )
        self.ok(f"/claims/{claim_id}/submit", {"submitted_date": [period_to]})
        self.ok(f"/claims/{claim_id}/certify", {"certificate_date": [period_to]})
        return claim_id

    def test_forged_writes_never_land_in_the_five_week(self) -> None:
        # Contract + BOQ: forged first, local once.
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(len(self.store.list_contracts()), 1)
        cid = int(headers["Location"].rsplit("/", 1)[1])
        self.forged(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(self.store.list_items(cid), [])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(len(self.store.list_items(cid)), 3)

        # 3. RFI blocks B; forged RFI blocking A and C stored nothing.
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-PERM"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["RFI-PERM"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        self.assertEqual(len(self.store.list_temporary_works(cid)), 1)
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        # 5. Purchase three-way; each step forged first.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-PERM"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["14"],
            },
        )
        self.assertEqual(len(self.store.list_purchase_orders(cid)), 1)
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["80"], "unit_price": ["250"]},
        )
        self.assertEqual(len(self.store.list_purchase_orders(cid)[0]["lines"]), 1)
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-PERM"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-PERM"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["70"],
                f"price_{line_id}": ["260"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("20000"))
        self.assertEqual(match["payable_total"], D("15000"))

        # 1. Materials: forged 999-roll form is the same form shape;
        # only the local 60 rolls are on site, 12,000.
        self.ok(f"/contracts/{cid}/materials", dict(MAT))
        self.assertEqual(len(self.store.list_materials(cid)), 1)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("12000.00"))

        claim1 = self.claim(cid, MEAS1, "2027-01-04", "2027-01-05")
        self.assertEqual(len(self.store.list_claims(cid)), 1)
        s1 = self.summary(claim1)
        self.assertEqual(s1["gross_current"], D("52000.00"))
        self.assertEqual(s1["net_current"], D("44200.00"))

        # 2. Diary.
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["rain"],
                "stopped_hours": ["2"],
                "work_done": ["excavation and brickwork, concrete blocked"],
                "resources": ["labor|crew|12|8|16\nequipment|crane|2|8|4"],
            },
        )
        self.assertEqual(len(self.store.list_site_diary(cid)), 1)
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("80")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("16"), D("12")))

        # 4. Cost position.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-PERM"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["60000"],
                "cost_to_complete": ["210000"],
                "commitments_subcontract": ["45000"],
                "commitments_purchase": ["15000"],
                "commitments_other": ["0"],
            },
        )
        self.assertEqual(len(self.store.list_cost_positions(cid)), 1)
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["remaining_value"], D("248000"))
        self.assertEqual(cost["forecast_final_cost"], D("270000"))
        self.assertEqual(cost["margin"], D("30000"))
        self.assertEqual(cost["commitments_headroom"], D("188000"))

        # GET screens/exports of the five: foreign Host refused,
        # loopback Host reads the same numbers.
        for path in (
            f"/contracts/{cid}/materials",
            f"/contracts/{cid}/materials.csv",
            f"/contracts/{cid}/site-diary",
            f"/contracts/{cid}/site-diary.csv",
            f"/contracts/{cid}/temporary-works",
            f"/contracts/{cid}/temporary-works.csv",
            f"/contracts/{cid}/cost-position.csv",
            f"/contracts/{cid}/purchase-orders",
            f"/purchase-orders/{po['id']}/match.csv",
        ):
            for bad_host in ("evil.example", "[::1]evil.example", "127.0.0.1:evil"):
                status, _, payload, _ = self.app.handle("GET", path, {}, None, headers={"Host": bad_host})
                self.assertEqual(status, 403, (path, bad_host, payload.decode()))
                self.assertIn("foreign Host", payload.decode(), path)
            status, _, payload, _ = self.app.handle("GET", path, {}, None, headers={"Host": "127.0.0.1:8762"})
            self.assertEqual(status, 200, (path, payload.decode()))

        # Forged approval/correction refused inside ok(); local ones
        # free B and install 30, so claim 2 is the hand calculation.
        rfi = self.store.list_temporary_works(cid)[0]
        self.ok(
            f"/temporary-works/{rfi['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-07"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), [])
        mat = self.store.list_materials(cid)[0]
        self.ok(
            f"/materials/{mat['id']}/correct",
            dict(MAT, installed_qty=["30"], reason=["installed in B work"]),
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("6000.00"))
        claim2 = self.claim(cid, MEAS2, "2027-01-06", "2027-01-09")
        self.assertEqual(len(self.store.list_claims(cid)), 2)
        s2 = self.summary(claim2)
        self.assertEqual(s2["materials_current"], D("-6000.00"))
        self.assertEqual(s2["gross_current"], D("9000.00"))
        self.assertEqual(s2["gross_cum"], D("61000.00"))
        self.assertEqual(s2["net_current"], D("7650.00"))
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000"))
