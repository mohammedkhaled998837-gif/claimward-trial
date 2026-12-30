"""Document transmittal register: sent / acknowledged / overdue ack.

The engineer records each transmittal as sent — reference, subject,
recipient, sent date — and writes the acknowledgement period in days
on every transmittal; the program invents no period and preselects
none.  Overdue is judged only at an as-of date the user declares.

Hand calculation: TR-1 sent 2027-01-04, 7 days, due 2027-01-11,
acknowledged 2027-01-09 on time.  TR-2 sent 2027-01-04, 3 days, due
2027-01-07, unacknowledged: at 2027-01-12 overdue 5 days.  TR-3 sent
2027-01-05, 2 days, due 2027-01-07, acknowledged 2027-01-10, late 3
days.  Totals standing 3, acknowledged 2, awaiting 1, overdue 1,
acknowledged late 1.  Correcting TR-2 to 10 days moves its due date
to 2027-01-14 and the overdue count at 2027-01-12 to 0.
"""

import unittest
from typing import Any, cast

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class TransmittalsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path: str, form: dict[str, Any] | None = None) -> Any:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form)

    def ok(self, path: str, form: dict[str, Any] | None = None) -> Any:
        status, _, payload, headers = self.post(path, form)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def refused(self, path: str, form: dict[str, Any], needle: str) -> None:
        status, _, payload, _ = self.post(path, form)
        self.assertEqual(status, 400, payload.decode())
        self.assertIn(needle, payload.decode())

    def add(self, reference: str, sent: str, days: str, **over: str) -> None:
        form = {
            "reference": [reference],
            "subject": [f"Drawings {reference}"],
            "recipient": ["Consultant"],
            "sent_date": [sent],
            "ack_days": [days],
            "notes": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        self.ok(f"/contracts/{self.cid}/transmittals", form)

    def row(self, reference: str) -> dict[str, Any]:
        return cast(
            "dict[str, Any]",
            next(r for r in self.store.list_transmittals(self.cid) if r["reference"] == reference),
        )

    def seed(self) -> None:
        self.add("TR-1", "2027-01-04", "7")
        self.add("TR-2", "2027-01-04", "3")
        self.add("TR-3", "2027-01-05", "2")
        self.ok(
            f"/transmittals/{self.row('TR-1')['id']}/acknowledge",
            {"ack_date": ["2027-01-09"], "ack_by": ["Consultant office"]},
        )
        self.ok(
            f"/transmittals/{self.row('TR-3')['id']}/acknowledge",
            {"ack_date": ["2027-01-10"], "ack_by": ["Consultant office"]},
        )

    def test_sent_acknowledged_overdue_hand_calc(self) -> None:
        self.seed()
        tr1, tr2, tr3 = self.row("TR-1"), self.row("TR-2"), self.row("TR-3")
        self.assertEqual(tr1["ack_due_date"], "2027-01-11")
        self.assertEqual(tr2["ack_due_date"], "2027-01-07")
        self.assertEqual(tr3["ack_due_date"], "2027-01-07")
        totals = self.store.transmittal_totals(self.cid, "2027-01-12")
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["acknowledged"], 2)
        self.assertEqual(totals["awaiting"], 1)
        self.assertEqual(totals["overdue"], 1)
        self.assertEqual(totals["overdue_references"], ["TR-2"])
        self.assertEqual(totals["acknowledged_late"], 1)
        judged = {r["reference"]: r for r in self.store.list_transmittals(self.cid, "2027-01-12")}
        self.assertEqual(judged["TR-2"]["days_overdue"], 5)
        self.assertEqual(judged["TR-3"]["days_late"], 3)
        self.assertEqual(judged["TR-1"]["days_late"], 0)
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/transmittals?as_of=2027-01-12")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("TR-2", text)
        self.assertIn("overdue", text)

    def test_correct_cancel_restore_and_ack_withdrawal(self) -> None:
        self.seed()
        tr2 = self.row("TR-2")
        self.ok(
            f"/transmittals/{tr2['id']}/correct",
            {"sent_date": ["2027-01-04"], "ack_days": ["10"], "reason": ["agreed period"]},
        )
        self.assertEqual(self.row("TR-2")["ack_due_date"], "2027-01-14")
        self.assertEqual(self.store.transmittal_totals(self.cid, "2027-01-12")["overdue"], 0)
        tr3 = self.row("TR-3")
        self.ok(f"/transmittals/{tr3['id']}/cancel", {"reason": ["sent in error"]})
        self.assertEqual(self.store.transmittal_totals(self.cid, "2027-01-12")["standing"], 2)
        self.ok(f"/transmittals/{tr3['id']}/restore", {"reason": ["was valid"]})
        self.assertEqual(self.store.transmittal_totals(self.cid, "2027-01-12")["standing"], 3)
        tr1 = self.row("TR-1")
        self.ok(f"/transmittals/{tr1['id']}/withdraw-ack", {"reason": ["wrong transmittal signed"]})
        self.assertEqual(self.store.transmittal_totals(self.cid, "2027-01-12")["acknowledged"], 1)
        self.ok(
            f"/transmittals/{tr1['id']}/acknowledge",
            {"ack_date": ["2027-01-09"], "ack_by": ["Consultant office"]},
        )
        self.assertEqual(self.store.transmittal_totals(self.cid, "2027-01-12")["acknowledged"], 2)

    def test_refusals_store_nothing(self) -> None:
        self.seed()
        before = len(self.store.list_transmittals(self.cid))
        self.refused(
            f"/contracts/{self.cid}/transmittals",
            {
                "reference": ["TR-9"],
                "subject": ["Specs"],
                "recipient": ["Consultant"],
                "sent_date": ["2027-01-06"],
                "ack_days": [""],
                "notes": [""],
            },
            "ack_days",
        )
        self.refused(
            f"/contracts/{self.cid}/transmittals",
            {
                "reference": ["tr-1"],
                "subject": ["Specs"],
                "recipient": ["Consultant"],
                "sent_date": ["2027-01-06"],
                "ack_days": ["5"],
                "notes": [""],
            },
            "TR-1",
        )
        tr2 = self.row("TR-2")
        self.refused(
            f"/transmittals/{tr2['id']}/acknowledge",
            {"ack_date": ["2027-01-03"], "ack_by": ["Consultant office"]},
            "before",
        )
        self.refused(
            f"/transmittals/{tr2['id']}/acknowledge",
            {"ack_date": ["2027-01-08"], "ack_by": [""]},
            "ack_by",
        )
        tr1 = self.row("TR-1")
        self.refused(
            f"/transmittals/{tr1['id']}/acknowledge",
            {"ack_date": ["2027-01-10"], "ack_by": ["Consultant office"]},
            "already acknowledged",
        )
        self.assertEqual(len(self.store.list_transmittals(self.cid)), before)
        self.assertEqual(self.row("TR-2")["ack_date"], "")

    def test_csv_requires_as_of_and_escapes_formulas(self) -> None:
        self.add("=TR-7", "2027-01-04", "3", subject="=SUM(A1)")
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/transmittals.csv")
        self.assertEqual(status, 400)
        self.assertIn("as_of", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/transmittals.csv?as_of=2027-01-12")
        self.assertEqual(status, 200)
        text = payload.decode("utf-8-sig")
        lines = text.strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("ack_due_date", lines[0])
        self.assertIn("'=TR-7", lines[1])
        self.assertIn("'=SUM(A1)", lines[1])
        self.assertIn("2027-01-07", lines[1])
        self.assertIn(",5,", lines[1])


if __name__ == "__main__":
    unittest.main()
