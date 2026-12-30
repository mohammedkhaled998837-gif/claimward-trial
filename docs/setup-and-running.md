# Setup and running

This page takes a new user from an empty folder to the first screen,
then covers the settings, the other ways to run the program, and how
its dependencies are kept current.

## What you need

Python 3.10 or newer is required, and CI checks 3.10, 3.11 and 3.12.
The only non-standard-library dependencies are openpyxl, which reads
`.xlsx` files, and structlog, which writes the structured JSON logs.
Both are pinned in `requirements.lock` and come from PyPI.

## Install and start

From the program folder, create the virtual environment, install the
locked dependencies, and start the program:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock
.venv/bin/python -m claimward
```

On Windows the same three steps are:

```bat
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.lock
.venv\Scripts\python -m claimward
```

Then open <http://127.0.0.1:8762> in the browser. The SQLite database
is created on first run. Installed as a package, `claimward --help`
prints usage and `claimward --version` prints the version, and neither
starts anything.

## Settings

Three environment variables are the only ones the program reads, and
`.env.example` documents each with its default. `CLAIMWARD_HOST` is
the bind interface, `CLAIMWARD_PORT` is the port, and `CLAIMWARD_DB`
is the SQLite database path, which defaults to `claimward.db`. There
is no hidden fourth variable.

A bad `CLAIMWARD_PORT`, whether text or a number outside 0–65535, is
refused by name before anything starts, and no database is created. A
bad `CLAIMWARD_HOST`, or a port already in use because a second copy
is running, is likewise refused by name before the database is opened.

Two copies on one database file wait for each other. If the database
stays locked in the other copy, the save is refused by name, nothing
is saved, and you retry from the screen.

## Checking that it is up

`GET /healthz` answers `{"status": "ok", "database": "ok"}` when the
program and its database are both up, which is what an operator or a
container healthcheck reads.

`GET /metrics` renders operator counters in Prometheus text format:
requests by method and status, request duration, database up and
schema version, and unexpected errors by exception type only. Error
tracking is local to the process and keeps the last 50 errors with
their time, method, path with record ids redacted, and type. It uses
no external service and records no exception message, form contents,
or record name. An unexpected error answers a named 500 instead of
dropping the connection.

The logs are structured JSON covering startup and each request's
method, path and status. They never carry form contents or record
names.

## Other ways to run it

Docker Compose builds the included `Dockerfile` and publishes the
program on the host loopback only:

```bash
docker compose up --build
```

Then open <http://127.0.0.1:8762>. Inside the container the program
binds every interface so the published port reaches it, it runs as a
non-root user with locked dependencies, its healthcheck reads
`/healthz`, and the database sits on the `claimward-data` volume at
`/data`, so it survives rebuilding the container.

Opening the folder in an editor with devcontainer support uses
`.devcontainer/devcontainer.json`, which provides Python 3.12,
installs both lock files into `.venv`, and forwards port 8762.

For development, the full-test environment installs both locks
together:

```bash
.venv/bin/pip install -r requirements.lock -r requirements-dev.lock
```

Then run the tests as the Tests chapter describes. The dev lock alone
is also self-contained, because it carries the runtime pins
`openpyxl`, `et-xmlfile` and `structlog` at the same versions as the
runtime lock, since the tests import them.

## Screen and print

Screen colours meet WCAG 2.1 AA contrast. Text is at least 4.5:1, and
form-control and alert borders are at least 3:1. The printed copy
keeps the header-row and alert-box fills and clear table gridlines,
and links print in the body text colour, not browser blue.

## Dependencies, audit and updates

The only runtime dependencies are pinned exactly in `pyproject.toml`:
`openpyxl==3.1.5` and `structlog==26.1.0`. Every dependency, runtime
and development, comes from PyPI only and is installed into the
program's own `.venv`, without sudo.

There are three lock files. `requirements.lock` is for runtime and
includes `et-xmlfile`, which openpyxl needs.
`requirements-dev.lock` holds the development tools — ruff, mypy,
pip-audit, coverage and pylint, with their transitive dependencies —
plus the runtime pins at the same versions, so the full-test
environment is self-contained from both locks together or from the dev
lock alone. `uv.lock` carries the same versions in uv's format.

CI runs `uv lock --check` to prove `uv.lock` matches
`pyproject.toml`, and `pip-audit -r requirements.lock` to audit the
locked runtime dependencies against known vulnerabilities. A
vulnerability or a stale lock fails the build.

Dependabot is configured weekly for pip and for github-actions in
`.github/dependabot.yml`. Its proposals are not applied automatically:
they are reviewed and must pass CI first. Updating a dependency by
hand means changing the pinned version in `pyproject.toml`, bringing
all three lock files to the same versions, running
`pip-audit -r requirements.lock` and the tests, and then merging.

## Sources

- WCAG 2.1 contrast minimum:
  <https://www.w3.org/TR/WCAG21/#contrast-minimum>
