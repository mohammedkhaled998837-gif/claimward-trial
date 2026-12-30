"""Full-test environment is self-contained and documented.

The test suite imports the runtime dependencies (openpyxl for xlsx
import, structlog), so requirements-dev.lock must carry every runtime
pin at the same version as requirements.lock: installing the dev lock
alone, or both locks together as documented, gives a complete
full-test environment. No pin may drift between the two locks.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIN = re.compile(r"^([A-Za-z0-9_.-]+)==([^\s;]+)")


def pins(name: str) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
        match = PIN.match(line.strip())
        if match:
            found.setdefault(match.group(1).lower(), set()).add(match.group(2))
    return found


class DevLockSelfContained4097Test(unittest.TestCase):
    def test_dev_lock_carries_every_runtime_pin_at_same_version(self) -> None:
        runtime = pins("requirements.lock")
        dev = pins("requirements-dev.lock")
        self.assertIn("openpyxl", runtime)
        for name, versions in runtime.items():
            self.assertIn(name, dev, f"{name} missing from requirements-dev.lock")
            self.assertEqual(dev[name], versions, f"{name} version drift between locks")

    def test_readme_documents_both_locks_for_full_tests(self) -> None:
        text = (ROOT / "README.md").read_text(encoding="utf-8") + (ROOT / "docs" / "setup-and-running.md").read_text(
            encoding="utf-8"
        )
        self.assertIn(".venv/bin/pip install -r requirements.lock -r requirements-dev.lock", text)
        self.assertIn("full-test environment installs both locks", text)
        self.assertIn("full-test environment", text)


if __name__ == "__main__":
    unittest.main()
