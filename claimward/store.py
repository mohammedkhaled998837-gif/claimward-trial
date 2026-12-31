"""SQLite storage.  Decimals are stored as TEXT so no binary floating
point ever touches money or quantities in the database either."""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .store_bindings_a import BindingsAMixin
from .store_bindings_b import BindingsBMixin
from .store_bindings_c import BindingsCMixin
from .store_bindings_d import BindingsDMixin
from .store_bindings_e import BindingsEMixin
from .store_bindings_f import BindingsFMixin
from .store_bindings_g import BindingsGMixin
from .store_claims import ClaimsMixin
from .store_contracts import ContractsMixin
from .store_index_corrections import (
    correction_amount,
)
from .store_previews import PreviewsMixin
from .store_schema import SCHEMA, apply_migrations
from .store_withholdings import WithholdingsMixin


@contextmanager
def _immediate(conn: sqlite3.Connection) -> Iterator[None]:
    """BEGIN IMMEDIATE: check-then-insert under the write lock, so a
    second process on the same file waits and then sees the row."""
    if conn.in_transaction:
        yield
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        conn.rollback()
        raise
    else:
        conn.commit()


# Bindings first: they must override the StoreHost stubs the other
# mixins inherit, exactly as the assignments in this class body did.
class Store(
    BindingsAMixin,
    BindingsBMixin,
    BindingsCMixin,
    BindingsDMixin,
    BindingsEMixin,
    BindingsFMixin,
    BindingsGMixin,
    ContractsMixin,
    ClaimsMixin,
    WithholdingsMixin,
    PreviewsMixin,
):
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._write_lock = threading.RLock()
        self._guard_local = threading.local()
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        try:
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA foreign_keys = ON")
            # Two copies of the program on one database file must wait for
            # each other's write lock, not fail raw or double-record.
            self.conn.execute("PRAGMA busy_timeout = 10000")
            if self.path != ":memory:":
                # WAL: a reader on the second copy never blocks the first
                # copy's commit (guard reads held SHARED locks, commits
                # waited out busy_timeout, and the waiting
                # copy then failed raw with 'database is locked').
                self.conn.execute("PRAGMA journal_mode = WAL")
            self.conn.executescript(SCHEMA)
            apply_migrations(self.conn)
            # Claim numbers are document identity: never reused, even after
            # cancelling the highest draft.  Backfill the counter for
            # databases created before it existed.
            self.conn.execute(
                "UPDATE contracts SET next_claim_number = MAX(next_claim_number,"
                " COALESCE((SELECT MAX(number) + 1 FROM claims"
                " WHERE claims.contract_id = contracts.id), 1))"
            )
            # VO number is identity per contract.  If an old database already
            # holds duplicates, still open so the user can withdraw them;
            # new duplicates are refused in create_variation regardless.
            try:
                self.conn.execute(
                    "CREATE UNIQUE INDEX IF NOT EXISTS variations_number_unique ON variations(contract_id, number)"
                )
            except sqlite3.IntegrityError:
                pass
            # A live owner-payment reference is identity per contract, even
            # across two processes; reversed payments keep their history and
            # may be re-recorded.  Old duplicates still open for correction.
            try:
                self.conn.execute(
                    "CREATE UNIQUE INDEX IF NOT EXISTS payments_reference_unique"
                    " ON payments(contract_id, reference) WHERE reversed = 0"
                )
            except sqlite3.IntegrityError:
                pass
            self.conn.commit()
        except BaseException:
            # Refusing the file (for example a database from a newer
            # release) must not leave the connection open: on Windows
            # that keeps the file locked against rename or delete
            # for as long as this process lives.
            self.conn.close()
            raise

    def close(self) -> None:
        self.conn.close()

    @contextmanager
    def immediate(self) -> Iterator[None]:
        with self._write_lock:
            with _immediate(self.conn):
                yield

    # Called by the archived_guard decorator (store_archive_guard.py)
    # that every mutating store method carries at its definition.
    def _refuse_if_archived(self, contract_id: int | None) -> None:
        if contract_id is None:
            return
        contract = self.get_contract(contract_id)
        if contract and contract.get("archived"):
            raise ValueError(
                "contract is archived"
                f" ({contract.get('archive_reason') or ''}); unarchive "
                "it from the contract page first. Nothing was saved."
            )

    # A plain function assigned in the class body would bind the store
    # instance as the row argument; keep it a static method.
    index_correction_amount = staticmethod(correction_amount)
