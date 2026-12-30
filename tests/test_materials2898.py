"""Materials on site enter the claim once, never twice.

Hand calculation: MAT-1 bricks for BOQ item C, delivered 40,
unit value 1000, contract percentage 75 written by the user.
On site 40 -> materials claim cumulative 40*1000*75% = 30,000.
Claim 1 measures C 10 (work 20,000) + materials 30,000 =
gross 50,000; retention 5% 2,500; advance recovery 10% 5,000;
net 42,500. Then 10 are installed (consumed by the measured
C 10): on site 30, materials cumulative 22,500.
Claim 2 measures C 10 more (work 20,000) + materials current
22,500-30,000 = -7,500 -> gross current 12,500. Cumulative
gross 62,500 = work 40,000 + materials still on site 22,500:
the installed 10 are paid in the work, not again as material.
"""

import json
import unittest
from decimal import Decimal

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
# Arabic material name below is user data, kept as written.
MAT = {
    "reference": ["MAT-1"],
    "name": ["طوب Bricks"],
    "boq_code": ["C"],
    "unit": ["m2"],
    "delivered_qty": ["40"],
    "installed_qty": ["0"],
    "unit_value": ["1000"],
    "contract_pct": ["75"],
    "recorded_on": ["2027-01-04"],
}


class MaterialsTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def ok(self, path, form=None, files=None):
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def summary(self, claim_id):
        claim = self.store.get_claim(claim_id)
        return from_jsonable(json.loads(claim["certified_snapshot_json"]))["summary"]

    def contract_with_boq(self):
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview_id]})
        return cid

    def claim(self, cid, qty_c, period_from, period_to):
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
        meas = (
            "claim_no,item_code,quantity_current,measured_date,location,notes\n"
            f"{claim_id},A,0,{period_to},axis-a,none\n"
            f"{claim_id},B,0,{period_to},axis-b,none\n"
            f"{claim_id},C,{qty_c},{period_to},axis-c,brickwork\n"
        ).encode()
        # measurement file claim_no is the claim number, not id; use store number
        number = self.store.get_claim(claim_id)["number"]
        meas = meas.replace(f"{claim_id},".encode(), f"{number},".encode())
        self.ok(
            f"/claims/{claim_id}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas.csv", meas)},
        )
        self.ok(f"/claims/{claim_id}/submit", {"submitted_date": [period_to]})
        self.ok(f"/claims/{claim_id}/certify", {"certificate_date": [period_to]})
        return claim_id

    def test_materials_enter_claim_once(self):
        cid = self.contract_with_boq()
        # No percentage written by the user: refused, nothing stored.
        status, _, payload, _ = self.post(f"/contracts/{cid}/materials", dict(MAT, contract_pct=[""]))
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.list_materials(cid), [])
        # Unknown BOQ code refused by name.
        status, _, payload, _ = self.post(f"/contracts/{cid}/materials", dict(MAT, boq_code=["ZZ"]))
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("ZZ", payload.decode())
        self.ok(f"/contracts/{cid}/materials", dict(MAT))
        # Same reference twice refused.
        status, _, payload, _ = self.post(f"/contracts/{cid}/materials", dict(MAT))
        self.assertEqual(status, 400, payload.decode())
        totals = self.store.materials_totals(cid)
        self.assertEqual(totals["on_site_qty"], D("40"))
        self.assertEqual(totals["claim_cum"], D("30000.00"))

        claim1 = self.claim(cid, 10, "2027-01-04", "2027-01-05")
        s1 = self.summary(claim1)
        self.assertEqual(s1["materials_current"], D("30000.00"))
        self.assertEqual(s1["gross_current"], D("50000.00"))
        self.assertEqual(s1["net_current"], D("42500.00"))

        # Install the 10 the measured work consumed.
        row = self.store.list_materials(cid)[0]
        status, _, payload, _ = self.post(
            f"/materials/{row['id']}/correct",
            dict(MAT, installed_qty=["41"], reason=["too much"]),
        )
        self.assertEqual(status, 400, payload.decode())
        self.ok(
            f"/materials/{row['id']}/correct",
            dict(MAT, installed_qty=["10"], reason=["installed in C work"]),
        )
        totals = self.store.materials_totals(cid)
        self.assertEqual(totals["on_site_qty"], D("30"))
        self.assertEqual(totals["installed_qty"], D("10"))
        self.assertEqual(totals["claim_cum"], D("22500.00"))

        claim2 = self.claim(cid, 10, "2027-01-06", "2027-01-12")
        s2 = self.summary(claim2)
        self.assertEqual(s2["materials_current"], D("-7500.00"))
        self.assertEqual(s2["gross_current"], D("12500.00"))
        self.assertEqual(s2["gross_cum"], D("62500.00"))

        # Screen + export show the position; import adds a second
        # material and a bad file imports nothing.
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}/materials", {}, None)
        self.assertEqual(status, 200)
        self.assertIn("22,500.00", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}/materials.csv", {}, None)
        self.assertEqual(status, 200)
        self.assertIn("MAT-1", payload.decode())
        bad = (
            b"reference,name,boq_code,unit,delivered_qty,installed_qty,unit_value,contract_pct,recorded_on\n"
            b"MAT-2,Sand,A,m3,10,0,200,,2027-01-05\n"
        )
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            files={"materials_file": ("mat.csv", bad)},
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("0 imported", payload.decode())
        self.assertEqual(len(self.store.list_materials(cid)), 1)
        good = bad.replace(b"200,,", b"200,50,")
        self.ok(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            files={"materials_file": ("mat.csv", good)},
        )
        self.assertEqual(len(self.store.list_materials(cid)), 2)
        # MAT-2: 10*200*50% = 1,000 on top of 22,500.
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("23500.00"))
