"""What every store mixin may assume about the composed Store.

The Store class owns the connection and write lock and combines the
domain mixins; cross-mixin helpers are declared here so each mixin
type-checks on its own.  Real implementations override these.
"""

from __future__ import annotations

import sqlite3
import threading

from .host_stub import host_stub


class StoreHost:
    conn: sqlite3.Connection
    _write_lock: threading.RLock
    _guard_local: threading.local

    immediate = host_stub
    get_contract = host_stub
    get_claim = host_stub
    list_items = host_stub
    list_claims = host_stub
    list_advance_instalments = host_stub
    file_already_imported = host_stub
    _refuse_if_archived = host_stub
    previous_position = host_stub
