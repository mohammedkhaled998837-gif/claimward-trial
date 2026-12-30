"""Shared test base: one pinned day for the whole suite.

The tests record submissions, certificates, payments and deliveries
dated through 2027 (a few planned dates reach 2029). The program
refuses an actual-event date after today, so the suite pins the one
``claimward.store_identity.today`` function to a day after every
recorded test date. The pin lives only here, inside the tests, as a
mock: the program has no environment variable or setting that moves
today, and outside the tests today() is the real calendar day.

Money-seven tests opt out and run on the real day, so a payment
dated tomorrow is refused for real there.
"""

from datetime import date
from unittest import mock

from claimward import store_identity

PINNED_TODAY = date(2030, 1, 1)

_pin = mock.patch.object(store_identity, "today", lambda: PINNED_TODAY)
_pin.start()
