"""Site diary: labor/equipment/weather linked to sheets and delays.

Hand figures (sheet 2899): 2027-01-05 labor gross 120 productive
112 idle 8, equipment gross 20 productive 15 idle 5, stopped 0.
2027-01-06 rain stopped 3, labor 50/40/10, equipment 5/0/5.
Two days: labor 170/152/18, equipment 25/15/10, stopped 3.
Cancel day 2 -> day 1 only; restore -> two-day totals.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
DAY1 = {
    "diary_date": ["2027-01-05"],
    "weather": ["clear"],
    "stopped_hours": ["0"],
    "work_done": ["excavation axis A, concrete axis B"],
    "resources": ["labor|carpenters|10|8|8\nlabor|steel fixers|5|8|0\nequipment|crane|1|8|2\nequipment|mixer|2|6|3"],
}
# Arabic resource name below is user data: it proves a
# Windows-1256 diary file keeps Arabic names exactly as written.
DAY2_CSV = (
    "diary_date;weather;stopped_hours;work_done;resource_kind;"
    "resource_name;count;hours_each;idle_hours\n"
    "2027-01-06;rain;3;work stopped by rain;labor;نجارين;10;5;10\n"
    "2027-01-06;rain;3;work stopped by rain;equipment;crane;1;5;5\n"
).encode("windows-1256")
MEAS = b"claim_no,item_code,quantity_current,measured_date,location,notes\n1,A,40,2027-01-05,axis-a,excavation\n"


class SiteDiary2899Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def totals(self):
        return self.store.site_diary_totals(self.cid)

    def test_diary_screen_import_links_and_totals(self):
        # Day 1 from the screen.
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/site-diary", dict(DAY1))
        self.assertEqual(status, 303, payload.decode())
        t = self.totals()
        self.assertEqual(t["days"], 1)
        self.assertEqual(t["labor_gross"], D("120"))
        self.assertEqual(t["labor_productive"], D("112"))
        self.assertEqual(t["labor_idle"], D("8"))
        self.assertEqual(t["equipment_gross"], D("20"))
        self.assertEqual(t["equipment_productive"], D("15"))
        self.assertEqual(t["equipment_idle"], D("5"))
        self.assertEqual(t["stopped_hours"], D("0"))

        # Same date twice refused by date, totals unchanged.
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/site-diary", dict(DAY1))
        self.assertEqual(status, 400)
        self.assertIn("2027-01-05", payload.decode())
        self.assertEqual(self.totals()["days"], 1)

        # Idle more than count x hours refused, nothing stored.
        bad = dict(DAY1, diary_date=["2027-01-07"], resources=["labor|crew|2|8|17"])
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/site-diary", bad)
        self.assertEqual(status, 400)
        self.assertIn("idle", payload.decode())
        self.assertEqual(self.totals()["days"], 1)

        # Blank weather refused by name.
        bad = dict(DAY1, diary_date=["2027-01-07"], weather=[""])
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/site-diary", bad)
        self.assertEqual(status, 400)
        self.assertIn("weather", payload.decode())

        # Day 2 by CSV import: Windows-1256, ';' delimiter named.
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/site-diary/import",
            {"encoding": ["windows-1256"]},
            files={"diary_file": ("diary.csv", DAY2_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode()
        self.assertIn("1", text)
        self.assertIn(";", text)
        t = self.totals()
        self.assertEqual(t["days"], 2)
        self.assertEqual(t["labor_gross"], D("170"))
        self.assertEqual(t["labor_productive"], D("152"))
        self.assertEqual(t["labor_idle"], D("18"))
        self.assertEqual(t["equipment_gross"], D("25"))
        self.assertEqual(t["equipment_productive"], D("15"))
        self.assertEqual(t["equipment_idle"], D("10"))
        self.assertEqual(t["stopped_hours"], D("3"))
        entries = self.store.list_site_diary(self.cid)
        day2 = next(e for e in entries if e["diary_date"] == "2027-01-06")
        names = [r["name"] for r in day2["resources"]]
        self.assertIn("نجارين", names)

        # Same file again: date already recorded, 0 imported.
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/site-diary/import",
            {"encoding": ["windows-1256"]},
            files={"diary_file": ("diary.csv", DAY2_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("0 imported", payload.decode())
        self.assertEqual(self.totals()["days"], 2)

        # A file with bad lines imports 0 and names every bad line.
        dirty = (
            b"diary_date,weather,stopped_hours,work_done,resource_kind,"
            b"resource_name,count,hours_each,idle_hours\n"
            b"2027-01-08,clear,0,work,labor,crew,0,8,0\n"
            b"2027-01-09,,0,work,labor,crew,2,8,99\n"
        )
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/site-diary/import",
            {"encoding": ["utf-8"]},
            files={"diary_file": ("dirty.csv", dirty)},
        )
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode()
        self.assertIn("0 imported", text)
        self.assertIn("line 2", text)
        self.assertIn("line 3", text)
        self.assertEqual(self.totals()["days"], 2)

        # Link day 1 to a measurement sheet and a delay event.
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview_id]})
        status, _, _, headers = self.post(
            f"/contracts/{self.cid}/claims",
            {
                "period_from": ["2027-01-04"],
                "period_to": ["2027-01-05"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
            },
        )
        self.assertEqual(status, 303)
        claim1 = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/claims/{claim1}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas.csv", MEAS)},
        )
        self.assertEqual(status, 303, payload.decode())
        sheet = self.store.list_measurement_sheets(claim1)[0]
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/claim-events",
            {
                "number": ["EV-RAIN"],
                "title_ar": ["مطر"],
                "title_en": ["Rain"],
                "cause": ["weather"],
                "event_start": ["2027-01-06"],
                "event_end": ["2027-01-06"],
                "notice_date": ["2027-01-07"],
                "notice_reference": ["N-1"],
                "notice_window_days": [""],
                "eot_days_claimed": ["1"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        event = self.store.list_claim_events(self.cid)[0]
        day1 = next(e for e in self.store.list_site_diary(self.cid) if e["diary_date"] == "2027-01-05")
        day2 = next(e for e in self.store.list_site_diary(self.cid) if e["diary_date"] == "2027-01-06")
        status, _, payload, _ = self.post(
            f"/site-diary/{day1['id']}/link-measurement",
            {"measurement_sheet_id": [str(sheet["id"])]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(
            f"/site-diary/{day2['id']}/link-delay",
            {"delay_kind": ["claim_event"], "delay_id": [str(event["id"])]},
        )
        self.assertEqual(status, 303, payload.decode())
        # Linking the same sheet twice refused, link count stays 1.
        status, _, payload, _ = self.post(
            f"/site-diary/{day1['id']}/link-measurement",
            {"measurement_sheet_id": [str(sheet["id"])]},
        )
        self.assertEqual(status, 400)
        entries = {e["diary_date"]: e for e in self.store.list_site_diary(self.cid)}
        self.assertEqual(len(entries["2027-01-05"]["measurement_links"]), 1)
        self.assertEqual(len(entries["2027-01-06"]["delay_links"]), 1)

        # Screen and export carry the same figures.
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/site-diary")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("170", text)
        self.assertIn("EV-RAIN", text)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/site-diary.csv")
        self.assertEqual(status, 200)
        csv_text = payload.decode("utf-8-sig")
        self.assertIn("2027-01-05", csv_text)
        self.assertIn("carpenters", csv_text)
        self.assertIn("72", csv_text)

        # Cancel day 2 with reason: totals back to day 1; restore.
        status, _, payload, _ = self.post(f"/site-diary/{day2['id']}/cancel", {"reason": ["rain day recorded twice"]})
        self.assertEqual(status, 303, payload.decode())
        t = self.totals()
        self.assertEqual(t["days"], 1)
        self.assertEqual(t["labor_gross"], D("120"))
        self.assertEqual(t["stopped_hours"], D("0"))
        status, _, payload, _ = self.post(
            f"/site-diary/{day2['id']}/restore", {"reason": ["it was the only rain record"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals()["labor_gross"], D("170"))

        # Correct day 1 weather with reason; history keeps the old.
        status, _, payload, _ = self.post(
            f"/site-diary/{day1['id']}/correct",
            {
                "weather": ["clear, wind"],
                "stopped_hours": ["0"],
                "work_done": ["excavation axis A, concrete axis B"],
                "resources": DAY1["resources"],
                "reason": ["wind noted in the signed diary"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        entry = next(e for e in self.store.list_site_diary(self.cid) if e["id"] == day1["id"])
        self.assertEqual(entry["weather"], "clear, wind")
        self.assertIn("clear", entry["history"])


if __name__ == "__main__":
    unittest.main()
