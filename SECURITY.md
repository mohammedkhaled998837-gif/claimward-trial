# Security Policy

## Supported versions

| Version | Supported |
| ------- | --------- |
| 0.1.x   | Yes       |

Only the latest 0.1.x release receives security fixes.

## Reporting a vulnerability

Please report suspected vulnerabilities through the repository's issue
tracker, or directly to the maintainer if the repository is not public.
Include the version, the steps to reproduce, and the effect you observed.
Do not attach a real database file or real contract data to a report; a
small made-up example that shows the problem is enough.

## How Claimward is meant to run

Claimward is a local-first program for one technical office. It stores its
data in a local SQLite database file (`claimward.db` by default, or the
path in `CLAIMWARD_DB`) and serves its screens over HTTP.

- It binds to `127.0.0.1` by default. `CLAIMWARD_HOST` can change the
  interface, and `CLAIMWARD_PORT` the port (default 8762).
- There are no user accounts or passwords. Anyone who can reach the
  listening port can use the program, so do not expose it to an untrusted
  network. If you bind it beyond localhost, put it behind your own
  authenticated, encrypted reverse proxy or VPN.
- Forms carry a CSRF token, and requests with a foreign `Origin`/`Host`
  or a missing or wrong token are refused.
- The database file and its backups contain your contract and payment
  data. Protect them like any other financial record: restrict file
  permissions and keep backups somewhere only trusted people can read.
- The only runtime dependency is openpyxl, pinned in
  `requirements.lock`. Install dependencies only from PyPI into the
  project's own virtual environment.
