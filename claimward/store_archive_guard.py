"""Archived contracts do not operate.

Archived contracts are excluded from the portfolio, so any work
recorded on one lands hidden.  The guard therefore covers every
mutation: a new claim, a payment, an approved VO, a BOQ import, a
subcontractor, a claim event, a settings change, a quantities
update, a submit and a certify on an archived contract.

Every mutating store method carries this decorator at its own
definition, naming its resolver kind (see store_archive_resolvers)
and its public Store method name, so no screen or side path can
operate on an archived contract: the refusal names the archive
reason and the unarchive path, and nothing is saved.  Reading, the
portfolio, backup, and archive/unarchive itself (the screen
correction path) stay open.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from typing import Any, ParamSpec, TypeVar, cast

from .store_archive_resolvers import ARCHIVED_RESOLVERS
from .store_host import StoreHost

P = ParamSpec("P")
R = TypeVar("R")


def archived_guard(kind: str, name: str) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Refuse the decorated store method on an archived contract.

    ``kind`` selects the resolver that maps the method's first
    argument (after the store) to a contract id; ``name`` is the
    public Store method name, used in the locked-database refusal.
    An unknown kind fails at import, when the decorator is applied.
    """
    resolver = ARCHIVED_RESOLVERS[kind]

    def decorate(original: Callable[P, R]) -> Callable[P, R]:
        def guarded(*args: P.args, **kwargs: P.kwargs) -> R:
            self = cast(StoreHost, args[0])
            # The guard reads and the write run under the same per-copy
            # write lock: same-copy threads share one connection, and a
            # guard read interleaved with another thread's transaction on
            # that connection (or holding a read lock against the other
            # copy's commit) otherwise surfaces raw
            # 'database is locked' instead of the named refusal.
            with self._write_lock:
                depth = getattr(self._guard_local, "depth", 0)
                self._guard_local.depth = depth + 1
                try:
                    if len(args) > 1:
                        target: Any = args[1]
                    else:
                        target = next(
                            (
                                kwargs[key]
                                for key in (
                                    "contract_id",
                                    "claim_id",
                                    "vo_id",
                                    "sub_id",
                                    "event_id",
                                    "payment_id",
                                    "deduction_id",
                                    "sheet_id",
                                    "preview_id",
                                    "original",
                                )
                                if key in kwargs
                            ),
                            None,
                        )
                    if resolver is None:
                        contract_id = target
                    elif resolver == "dict":
                        contract_id = target.get("contract_id") if isinstance(target, dict) else None
                    elif target is None:
                        contract_id = None
                    else:
                        row = self.conn.execute(resolver, (target,)).fetchone()
                        contract_id = row[0] if row else None
                    self._refuse_if_archived(contract_id)
                    return original(*args, **kwargs)
                except sqlite3.OperationalError as exc:
                    if "locked" not in str(exc) and "busy" not in str(exc):
                        raise
                    if depth == 0 and self.conn.in_transaction:
                        self.conn.rollback()
                    raise ValueError(
                        f"database is locked by another copy of Claimward, "
                        f"so {name} was refused and nothing was saved; "
                        "wait for the other copy to finish and try again"
                    ) from exc
                finally:
                    self._guard_local.depth = depth

        guarded.__name__ = name
        setattr(guarded, "__archived_guard__", (kind, name))
        return guarded

    return decorate
