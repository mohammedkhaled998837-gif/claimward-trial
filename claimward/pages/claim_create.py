"""Claim creation handlers composed from job modules."""

from __future__ import annotations

from .claim_creation import ClaimCreationMixin
from .claim_form import ClaimFormMixin
from .claim_scalars import ClaimScalarsMixin
from .claim_validation import ClaimValidationMixin

__all__ = [
    "ClaimCreateMixin",
    "ClaimFormMixin",
    "ClaimScalarsMixin",
    "ClaimCreationMixin",
    "ClaimValidationMixin",
]


class ClaimCreateMixin(ClaimFormMixin, ClaimScalarsMixin, ClaimCreationMixin, ClaimValidationMixin):
    pass
