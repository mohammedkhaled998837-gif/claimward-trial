"""A missing non-date field is not refused as a missing date.

The bilingual required-field refusals added for dates must not
label a missing text, count, or money field as a date in Arabic.
"""

import unittest

from claimward.store_fields import date_field, money_field, text_field, whole_field


class RequiredFieldLabelTest(unittest.TestCase):
    def test_generic_fields_are_not_called_dates(self):
        for fn, name in ((text_field, "issues"), (whole_field, "days_worked"), (money_field, "amount")):
            with self.assertRaises(ValueError) as ctx:
                fn({}, name)
            message = str(ctx.exception)
            self.assertIn(name, message)
            self.assertNotIn("التاريخ", message)

    def test_date_field_still_says_date(self):
        with self.assertRaises(ValueError) as ctx:
            date_field({}, "period_from")
        self.assertIn("التاريخ", str(ctx.exception))
