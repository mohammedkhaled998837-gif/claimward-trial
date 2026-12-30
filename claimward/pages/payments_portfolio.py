"""Payments and portfolio handlers, split by job."""

from __future__ import annotations

from .payments import PaymentsMixin
from .portfolio import PortfolioMixin


class PaymentsPortfolioMixin(PaymentsMixin, PortfolioMixin):
    pass
