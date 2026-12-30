"""The dispatch route table, split by section group.

Parts keep the original order: dispatch tries routes top to bottom,
so part order and order inside each part are behavior.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from . import (
    part01_claims,
    part02_forecasts,
    part03_extensions,
    part04_registers_a,
    part05_registers_b,
    part06_registers_c,
    part07_registers_d,
    part08_registers_e,
    part09_variations,
    part10_closing,
)

Route = tuple[str, str, Callable[[re.Match[str]], tuple[int, str, bytes, dict[str, str]]]]


def build_routes(
    app: Any, form: dict[str, Any], files: dict[str, tuple[str, bytes]], query: dict[str, str]
) -> list[Route]:
    routes: list[Route] = []
    routes += part01_claims.routes(app, form, files, query)
    routes += part02_forecasts.routes(app, form, files, query)
    routes += part03_extensions.routes(app, form, files, query)
    routes += part04_registers_a.routes(app, form, files, query)
    routes += part05_registers_b.routes(app, form, files, query)
    routes += part06_registers_c.routes(app, form, files, query)
    routes += part07_registers_d.routes(app, form, files, query)
    routes += part08_registers_e.routes(app, form, files, query)
    routes += part09_variations.routes(app, form, files, query)
    routes += part10_closing.routes(app, form, files, query)
    return routes
