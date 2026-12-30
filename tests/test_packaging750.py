"""Packaging and CI gates: installed package must contain every subpackage."""

from __future__ import annotations

import unittest
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10: tomli is pinned in the dev lock
    import tomli as tomllib

ROOT = Path(__file__).resolve().parent.parent


class Packaging750Tests(unittest.TestCase):
    def test_setuptools_find_includes_pages_subpackage(self) -> None:
        config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        find = config["tool"]["setuptools"]["packages"]["find"]
        self.assertIn("claimward*", find["include"])

    def test_ci_installs_clean_and_opens_first_page(self) -> None:
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("python -m venv", ci)
        self.assertIn('bin/python" -m claimward', ci)
        self.assertIn("urllib.request", ci)

    def test_ci_guide_gates_present(self) -> None:
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertTrue(config["tool"]["mypy"]["strict"])
        self.assertIn("duplicate-code", ci)
        self.assertIn("coverage run", ci)
        self.assertIn("fail_under", config["tool"]["coverage"]["report"])

    def test_health_endpoint_answers_ok(self) -> None:
        from claimward.store import Store
        from claimward.web import App

        app = App(Store(":memory:"))
        status, content_type, payload, _ = app.handle("GET", "/healthz", headers={"Host": "127.0.0.1"})
        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        self.assertIn(b'"ok"', payload)
        status, _, _, _ = app.handle("GET", "/healthz", headers={"Host": "evil.example"})
        self.assertEqual(status, 403)

    def test_operator_files_present(self) -> None:
        for name in (".env.example", "Dockerfile", ".github/dependabot.yml"):
            self.assertTrue((ROOT / name).is_file(), name)


if __name__ == "__main__":
    unittest.main()
