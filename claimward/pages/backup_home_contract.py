"""Backup, home, and contract handlers composed from job modules."""

from __future__ import annotations

from .backup import BackupMixin
from .contract_form import ContractFormMixin
from .contract_page import ContractPageMixin
from .home import HomeMixin

__all__ = [
    "BackupHomeContractMixin",
    "BackupMixin",
    "HomeMixin",
    "ContractFormMixin",
    "ContractPageMixin",
]


class BackupHomeContractMixin(BackupMixin, HomeMixin, ContractFormMixin, ContractPageMixin):
    pass
