"""Employer taking over after completion (SPD GCC 58.1).

Hand dates: completion certificate 2027-04-09 on the certified final
claim, so the employer takes over Site and Works within seven days:
deadline 2027-04-16. At as-of 2027-04-14, 2 days left; at 2027-04-20,
4 days overdue. Taking over recorded 2027-04-19 is late by 3 days and
is shown named, not refused. The checklist item records evidence and
date from the screen like every other item; nothing is pre-ticked.
"""

import unittest

from tests.test_after_final import AfterFinalTest


class TakingOver1310Test(AfterFinalTest):
    def page(self, as_of):
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/final-checklist?as_of={as_of}", {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_deadline_from_completion_certificate(self):
        text = self.page("2027-04-14")
        self.assertIn("0/13", text)
        self.assertIn("GCC 58.1", text)
        self.assertIn("2027-04-09", text)
        self.assertIn("2027-04-16", text)
        self.assertIn("2 days left", text)
        text = self.page("2027-04-20")
        self.assertIn("2027-04-16", text)
        self.assertIn("4 days overdue", text)

    def test_recorded_late_taking_over_named_not_refused(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/final-checklist/taking_over",
            {
                "status": ["done"],
                "evidence_ref": ["TO-1310"],
                "recorded_date": ["2027-04-19"],
                "reason": [""],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        text = self.page("2027-04-20")
        self.assertIn("1/13", text)
        self.assertIn("TO-1310", text)
        self.assertIn("late by 3 days", text)

    def test_recorded_on_time_taking_over(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/final-checklist/taking_over",
            {
                "status": ["done"],
                "evidence_ref": ["TO-1310B"],
                "recorded_date": ["2027-04-16"],
                "reason": [""],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        text = self.page("2027-04-20")
        self.assertIn("within the seven days", text)
        self.assertNotIn("late by", text)


if __name__ == "__main__":
    unittest.main()
