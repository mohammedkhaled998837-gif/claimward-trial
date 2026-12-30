# Setup and running

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock
.venv/bin/python -m claimward
```

```bat
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.lock
.venv\Scripts\python -m claimward
```

`GET /healthz` answers `{"status": "ok", "database": "ok"}`.
Source: <https://www.w3.org/TR/WCAG21/#contrast-minimum>

Then open <http://127.0.0.1:8762>. Override the port with
`CLAIMWARD_PORT`, the bind interface with `CLAIMWARD_HOST`, and the
SQLite database path with `CLAIMWARD_DB` (default `claimward.db`);
all three are documented in `.env.example`. A bad `CLAIMWARD_PORT`
(text, or a number outside 0–65535) is refused by name before
anything starts and no database is created, and a bad
`CLAIMWARD_HOST` or a port already in use (a second instance) is
likewise refused by name before the database is opened. The non-stdlib
dependencies are openpyxl for reading `.xlsx` and structlog for
structured JSON logs (startup and each request's method, path and
status; never form contents or record names), pinned in
`requirements.lock` from PyPI. Operator/container healthcheck:
`GET /healthz` answers `{"status": "ok", "database": "ok"}`.
`GET /metrics` renders operator counters in Prometheus text format
(requests by method/status, duration, database up and schema
version, unexpected errors by exception type only): error tracking
is local to the process (the last 50: time, method, path with
record ids redacted, type), with no external service and no
exception message, form contents, or record name. An unexpected
error answers a named 500 instead of dropping the connection.
A `Dockerfile` is included (locked dependencies, non-root user,
healthcheck on `/healthz`, database on the `/data` volume).
Screen colours meet WCAG 2.1 AA contrast: text at least 4.5:1
and form-control and alert borders at least 3:1
(<https://www.w3.org/TR/WCAG21/#contrast-minimum>). The printed copy
keeps the header-row and alert-box fills and clear table gridlines,
and links print in the body text colour, not browser blue.

Two copies on one database file wait for
each other; if the database stays locked in the other copy the save
is refused by name, nothing is saved, and you retry from the screen.

## Requirements and first command

`requirements.lock`, then `.venv/bin/python -m claimward`

Python 3.10 or newer is required (CI checks 3.10, 3.11 and
3.12). The first thing a new user types, from the program
folder, is the three lines above: create `.venv`, install the
locked dependencies from `requirements.lock`, then
`.venv/bin/python -m claimward` (on Windows,
`.venv\Scripts\python -m claimward`) and open
<http://127.0.0.1:8762>. The SQLite database is created on
first run at the path `CLAIMWARD_DB` names. Installed as a
package, the first command `claimward --help` prints usage and
`claimward --version` prints the version, starting nothing.

## Other ways to run it

  (`docker compose up --build`, then open the same address;
  the database is on the `claimward-data` volume and survives
  rebuilds.)
(Open the folder in an editor
  with devcontainer support; `.devcontainer/devcontainer.json`
  provides Python 3.12, installs both lock files into `.venv`,
  and forwards port 8762.)
  Some setups use `.venv/bin/pip install -r requirements.lock -r requirements-dev.lock`
  (For development, the full-test environment installs both locks
  together: `.venv/bin/pip install -r requirements.lock -r requirements-dev.lock`,
  then run the tests as in the Tests section below; the dev lock
  alone is also self-contained because it carries the runtime pins
  `openpyxl`, `et-xmlfile` and `structlog` at the same versions as
  the runtime lock, since the tests import them.)

(`CLAIMWARD_HOST`, `CLAIMWARD_PORT` and `CLAIMWARD_DB`),
(Those three variables are the only ones the
program reads; they are documented with their defaults in
`.env.example`, and there is no hidden fourth one.)

## Dependencies, audit and updates

The only runtime dependencies are pinned exactly in
`pyproject.toml`: `openpyxl==3.1.5` and `structlog==26.1.0`. Every
dependency (runtime and development) comes from PyPI only and is
installed into the program's own `.venv`, without sudo. There are
three lock files: `requirements.lock` for runtime (including
`et-xmlfile`, which openpyxl needs), `requirements-dev.lock` for
the development tools (ruff, mypy, pip-audit, coverage, pylint and
their transitive dependencies, plus the runtime pins at the same
versions so the full-test environment is self-contained from both
locks together or the dev lock alone), and `uv.lock` carrying the same
versions in uv's format. CI runs `uv lock --check` to prove
`uv.lock` matches `pyproject.toml`, and
`pip-audit -r requirements.lock` to audit the locked runtime
dependencies against known vulnerabilities; a vulnerability or a
stale lock fails the build. Dependabot is configured weekly for
pip and for github-actions in `.github/dependabot.yml`; its
proposals are not applied automatically — they are reviewed and
must pass CI first. Updating a dependency by hand means: change
the pinned version in `pyproject.toml`, bring all three lock files
to the same versions, run `pip-audit -r requirements.lock` and
the tests, then merge.
On Windows, the same three steps use `py -3.12 -m venv .venv`,
`.venv\Scripts\pip install -r requirements.lock`, and
`.venv\Scripts\python -m claimward`, as shown above.

- **Docker Compose**: run `docker compose up --build`, then open
  <http://127.0.0.1:8762>. The database sits on the volume named
  `claimward-data`, so it survives rebuilding the container.
