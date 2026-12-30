"""The one stub body every host declaration shares.

PageHost and StoreHost declare cross-mixin helpers so each mixin
type-checks on its own; the real implementations live in the mixin
named for that job and override these declarations.  Calling a
declaration on the host alone is a programming error, never a
user-facing answer, so it raises NotImplementedError.
"""

from __future__ import annotations

from typing import Any


def host_stub(*args: Any, **kwargs: Any) -> Any:
    raise NotImplementedError
