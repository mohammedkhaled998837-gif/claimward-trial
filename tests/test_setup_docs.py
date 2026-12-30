"""Setup documentation guard: compose, devcontainer, README first command."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class SetupDocsTest(unittest.TestCase):
    def test_compose_builds_dockerfile_with_port_and_volume(self) -> None:
        text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        self.assertIn("build: .", text)
        # Published on the host loopback only; inside the container the
        # program still binds every interface so the mapping reaches it.
        self.assertIn('"127.0.0.1:8762:8762"', text)
        self.assertNotIn('"8762:8762"', text)
        self.assertIn("CLAIMWARD_HOST=0.0.0.0", text)
        self.assertIn("/data", text)
        self.assertIn("CLAIMWARD_DB=/data/claimward.db", text)

    def test_devcontainer_is_valid_and_installs_locked_deps(self) -> None:
        data = json.loads((ROOT / ".devcontainer" / "devcontainer.json").read_text(encoding="utf-8"))
        self.assertIn("python", str(data.get("image", "")).lower())
        self.assertIn("requirements.lock", str(data.get("postCreateCommand", "")))
        self.assertIn(8762, data.get("forwardPorts", []))

    def test_readme_setup_first_command_and_alternatives(self) -> None:
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "## Install and run",
            "python3 -m venv .venv",
            ".venv/bin/pip install -r requirements.lock",
            ".venv/bin/python -m claimward",
            "py -3.12 -m venv .venv",
            ".venv\\Scripts\\pip install -r requirements.lock",
            ".venv\\Scripts\\python -m claimward",
            "http://127.0.0.1:8762",
            "docker compose up --build",
            ".devcontainer",
            "CLAIMWARD_HOST",
            "CLAIMWARD_PORT",
            "CLAIMWARD_DB",
            "requirements-dev.lock",
            "Python 3.10",
        ):
            self.assertIn(needle, text)
        chapter = (ROOT / "docs" / "setup-and-running.md").read_text(encoding="utf-8")
        self.assertIn("# Setup and running", chapter)

    def test_env_example_matches_documented_variables(self) -> None:
        env = (ROOT / ".env.example").read_text(encoding="utf-8")
        for name in ("CLAIMWARD_HOST", "CLAIMWARD_PORT", "CLAIMWARD_DB"):
            self.assertIn(f"{name}=", env)


if __name__ == "__main__":
    unittest.main()
