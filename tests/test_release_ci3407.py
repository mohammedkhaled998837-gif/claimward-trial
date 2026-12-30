"""Release CI: built package installs clean and its first command works.

A user who installs Claimward runs ``claimward --help`` first.  That
must print usage and exit, never start the server.  CI must prove the
whole path on the built wheel, not only on the source tree.
"""

from __future__ import annotations

import contextlib
import io
import unittest
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10: tomli is pinned in the dev lock
    import tomli as tomllib

ROOT = Path(__file__).resolve().parent.parent


class ReleaseCi3407Tests(unittest.TestCase):
    def test_console_script_entry_point_declared(self) -> None:
        config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        scripts = config["project"]["scripts"]
        self.assertEqual(scripts["claimward"], "claimward.__main__:main")

    def test_ci_release_job_builds_wheel_and_installs_it_clean(self) -> None:
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("release:", ci)
        self.assertIn("pip wheel", ci)
        self.assertIn("dist/*.whl", ci)
        self.assertIn("claimward --help", ci)
        self.assertIn("claimward --version", ci)

    def test_help_prints_usage_and_exits_without_serving(self) -> None:
        from claimward.__main__ import main

        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as ctx:
            main(["--help"])
        self.assertEqual(ctx.exception.code, 0)
        text = out.getvalue()
        self.assertIn("claimward", text)
        self.assertIn("CLAIMWARD_PORT", text)
        self.assertIn("--version", text)

    def test_version_prints_package_version(self) -> None:
        from claimward import __version__
        from claimward.__main__ import main

        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as ctx:
            main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn(__version__, out.getvalue())

    def test_unknown_argument_refused_by_name(self) -> None:
        from claimward.__main__ import main

        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as ctx:
            main(["--bogus"])
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("--bogus", err.getvalue())


if __name__ == "__main__":
    unittest.main()
