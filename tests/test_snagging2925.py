"""Snagging / punch list in the defects register, by location and
responsible party, with reinspection.

Hand calculation (sheet 2925): SN-1 Lobby/painting due 2027-01-10,
SN-2 Lobby/plumbing due 2027-01-12, SN-3 Roof/waterproofing due
2027-01-09. At 2027-01-11: open 3, overdue 2 (SN-1, SN-3), Lobby 2
Roof 1. SN-1 ready + reinspection pass 01-11 -> closed, open 2
overdue 1. SN-3 ready, reinspection fail -> open again, count 1.
An open snag never blocks retention; a defect notice still does.
"""

import unittest
from datetime import date
from typing import Any, cast

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

TODAY = date(2027, 1, 11)


class SnaggingTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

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

    def add_snag(self, ref: str, location: str, party: str, due: str) -> None:
        self.ok(
            f"/contracts/{self.cid}/snagging",
            {
                "reference": [ref],
                "location": [location],
                "description": [f"snag {ref}"],
                "responsible_party": [party],
                "raised_date": ["2027-01-05"],
                "due_date": [due],
            },
        )

    def snag(self, ref: str) -> dict[str, Any]:
        return next(s for s in self.store.list_snags(self.cid) if s["number"] == ref)

    def test_snagging_hand_calc(self) -> None:
        self.add_snag("SN-1", "Lobby", "painting subcontractor", "2027-01-10")
        self.add_snag("SN-2", "Lobby", "plumbing subcontractor", "2027-01-12")
        self.add_snag("SN-3", "Roof", "waterproofing subcontractor", "2027-01-09")
        totals = self.store.snag_totals(self.cid, TODAY)
        self.assertEqual(totals["open"], 3)
        self.assertEqual(totals["overdue"], 2)
        self.assertEqual(totals["overdue_refs"], ["SN-1", "SN-3"])
        self.assertEqual(totals["by_location"], {"Lobby": 2, "Roof": 1})
        self.assertEqual(totals["by_party"]["painting subcontractor"], 1)
        # An open snag is not a GCC 38 notice: retention gate empty.
        self.assertEqual(self.store.open_defect_notices(self.cid), [])

        sn1 = self.snag("SN-1")
        self.ok(f"/snags/{sn1['id']}/ready", {"ready_date": ["2027-01-11"]})
        self.ok(
            f"/snags/{sn1['id']}/reinspect",
            {
                "outcome": ["pass"],
                "reinspection_date": ["2027-01-11"],
                "reinspector": ["consultant engineer"],
            },
        )
        self.assertEqual(self.snag("SN-1")["status"], "closed")
        totals = self.store.snag_totals(self.cid, TODAY)
        self.assertEqual((totals["open"], totals["overdue"], totals["closed"]), (2, 1, 1))

        sn3 = self.snag("SN-3")
        self.ok(f"/snags/{sn3['id']}/ready", {"ready_date": ["2027-01-11"]})
        self.ok(
            f"/snags/{sn3['id']}/reinspect",
            {
                "outcome": ["fail"],
                "reinspection_date": ["2027-01-11"],
                "reinspector": ["consultant engineer"],
                "reason": ["ponding still there"],
            },
        )
        sn3 = self.snag("SN-3")
        self.assertEqual(sn3["status"], "open")
        self.assertEqual(sn3["reinspection_count"], 1)
        self.assertIn("ponding still there", sn3["history"])

        # Screen + CSV export carry the same list.
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/snagging")
        self.assertEqual(status, 200)
        self.assertIn("SN-3", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/snagging.csv")
        self.assertEqual(status, 200)
        lines = payload.decode("utf-8-sig").strip().splitlines()
        self.assertEqual(len(lines), 4)  # header + 3 snags

    def test_refusals_store_nothing(self) -> None:
        self.add_snag("SN-1", "Lobby", "painting subcontractor", "2027-01-10")
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/snagging",
            {
                "reference": ["sn-1"],
                "location": ["Lobby"],
                "description": ["duplicate"],
                "responsible_party": ["painting subcontractor"],
                "raised_date": ["2027-01-05"],
                "due_date": ["2027-01-10"],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("SN-1", payload.decode())
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/snagging",
            {
                "reference": ["SN-9"],
                "location": [""],
                "description": ["no location"],
                "responsible_party": ["painting subcontractor"],
                "raised_date": ["2027-01-05"],
                "due_date": ["2027-01-10"],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("location", payload.decode())
        self.assertEqual(len(self.store.list_snags(self.cid)), 1)
        # Reinspection before ready is refused by name.
        sn1 = self.snag("SN-1")
        status, _, payload, _ = self.post(
            f"/snags/{sn1['id']}/reinspect",
            {
                "outcome": ["pass"],
                "reinspection_date": ["2027-01-11"],
                "reinspector": ["consultant engineer"],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.snag("SN-1")["status"], "open")

    def test_defect_notice_still_gates_and_snag_withdraw_restore(self) -> None:
        self.store.create_defect_notice(
            self.cid,
            {
                "number": "DN-1",
                "description": "cracked tile",
                "notice_date": "2027-01-05",
                "repair_deadline": "2027-01-20",
            },
        )
        self.add_snag("SN-1", "Lobby", "painting subcontractor", "2027-01-10")
        self.assertEqual([d["number"] for d in self.store.open_defect_notices(self.cid)], ["DN-1"])
        sn1 = self.snag("SN-1")
        self.ok(f"/snags/{sn1['id']}/withdraw", {"reason": ["raised twice"]})
        self.assertEqual(self.store.snag_totals(self.cid, TODAY)["open"], 0)
        self.ok(f"/snags/{sn1['id']}/restore", {"reason": ["it stands"]})
        self.assertEqual(self.store.snag_totals(self.cid, TODAY)["open"], 1)

    def test_reference_identity_spans_both_kinds(self) -> None:
        # One register: a snag reference that is a recorded defect
        # notice number (or a case variant of it) is the same
        # identity — refused by name, nothing stored, never a raw
        # UNIQUE error. The reverse direction holds too.
        self.store.create_defect_notice(
            self.cid,
            {
                "number": "X-1",
                "description": "crack",
                "notice_date": "2027-01-05",
                "repair_deadline": "2027-01-20",
            },
        )
        for ref in ("X-1", "x-1"):
            status, _, payload, _ = self.post(
                f"/contracts/{self.cid}/snagging",
                {
                    "reference": [ref],
                    "location": ["Stair"],
                    "description": ["tiles"],
                    "responsible_party": ["tiling"],
                    "raised_date": ["2027-01-06"],
                    "due_date": ["2027-01-12"],
                },
            )
            self.assertEqual(status, 400, payload.decode())
            self.assertIn("X-1", payload.decode())
        self.assertEqual(self.store.list_snags(self.cid), [])
        self.add_snag("SN-9", "Roof", "waterproofing", "2027-01-12")
        with self.assertRaises(ValueError) as caught:
            self.store.create_defect_notice(
                self.cid,
                {
                    "number": "sn-9",
                    "description": "leak",
                    "notice_date": "2027-01-06",
                    "repair_deadline": "2027-01-20",
                },
            )
        self.assertIn("SN-9", str(caught.exception))
        self.assertEqual([d["number"] for d in self.store.list_defect_notices(self.cid)], ["X-1"])


if __name__ == "__main__":
    unittest.main()
