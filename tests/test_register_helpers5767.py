"""Shared register helpers speak English only, values unchanged."""

import re
import unittest

from claimward.pages.register import (
    entry_card_tail,
    incident_inputs,
    practice_select,
    review_inputs,
    vehicle_incident_inputs,
    withdraw_form,
)

ARABIC = re.compile(r"[\u0600-\u06ff]")


class RegisterHelpersEnglishTest(unittest.TestCase):
    def test_helpers_english_only_values_unchanged(self) -> None:
        row = {"id": 7, "status": "standing", "history": "opened"}
        outputs = {
            "tail": entry_card_tail("slug", row, [], "Cancel entry", "Restore entry"),
            "withdraw": withdraw_form("slug", row, "withdraw", "Withdraw"),
            "practice": practice_select(),
            "incident": incident_inputs("Incident state"),
            "review": review_inputs(),
            "vehicle": vehicle_incident_inputs("vehicle", "Vehicle", "not yet done"),
        }
        for name, html in outputs.items():
            self.assertIsNone(ARABIC.search(html), name)
        self.assertIn("placeholder='Reason' required", outputs["tail"])
        self.assertIn("action='/slug/7/cancel'", outputs["tail"])
        self.assertIn("placeholder='Reason for withdrawal' required", outputs["withdraw"])
        self.assertIn("action='/slug/7/withdraw'", outputs["withdraw"])
        for value in ("corrupt", "fraudulent", "collusive", "coercive", "obstructive"):
            self.assertIn(f"<option value='{value}'>{value}</option>", outputs["practice"])
        self.assertIn("<label>Practice *</label>", outputs["practice"])
        self.assertIn("<option value=''>choose</option>", outputs["practice"])
        self.assertIn("<option value='none'>none recorded</option>", outputs["incident"])
        self.assertIn("<option value='occurred'>occurred</option>", outputs["incident"])
        self.assertIn("<label>Incident date</label>", outputs["incident"])
        self.assertIn("<label>Incident description</label>", outputs["incident"])
        self.assertIn("<label>Action taken</label>", outputs["incident"])
        self.assertIn("<option value='reviewed'>reviewed</option>", outputs["review"])
        self.assertIn("<option value='not_yet'>not yet reviewed</option>", outputs["review"])
        self.assertIn("<label>Review state *</label>", outputs["review"])
        self.assertIn("<label>Review date</label>", outputs["review"])
        self.assertIn("<label>Review result</label>", outputs["review"])
        self.assertIn("<label>Incident date *</label>", outputs["vehicle"])
        self.assertIn("<label>Location *</label>", outputs["vehicle"])
        self.assertIn("<label>Damage *</label>", outputs["vehicle"])
        self.assertIn("<label>Cause *</label>", outputs["vehicle"])
        self.assertIn("<label>Follow-up state *</label>", outputs["vehicle"])
        self.assertIn("<option value='done'>done</option>", outputs["vehicle"])
        self.assertIn("<option value='not_yet'>not yet done</option>", outputs["vehicle"])
        self.assertIn("<label>Follow-up</label>", outputs["vehicle"])
        for field in (
            "reason",
            "practice",
            "incident_state",
            "incident_date",
            "incident_description",
            "incident_action",
            "review_state",
            "review_date",
            "review_result",
            "vehicle",
            "location",
            "damage",
            "cause",
            "follow_up_state",
            "follow_up",
        ):
            joined = "".join(outputs.values())
            self.assertIn(f"name='{field}'", joined)


if __name__ == "__main__":
    unittest.main()
