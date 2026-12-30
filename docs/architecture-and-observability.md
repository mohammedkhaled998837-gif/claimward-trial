# Architecture and observability

Claimward is one local process on the technical-office machine.
Its layers: `claimward/web.py` and the `claimward/routes/`
modules receive and dispatch requests, the `claimward/pages/`
modules render screens and forms, the `claimward/store*.py`
modules read and write the SQLite database (one file, schema
upgraded in numbered steps on open), and `claimward/domain.py`
computes the claim. Every screen is one English left-to-right
document (`lang='en' dir='ltr'`), and figures inside it are
left-to-right isolated (`direction:ltr` with
`unicode-bidi:isolate`) so surrounding text cannot reorder
a number, a negative one above all. Money is `Decimal` end to end and stored as
TEXT, so no float ever touches an amount. There is no external
server or cloud account: the data stays on the machine, and the
backup is the database file itself.

The operator gets three signals, all from the same process:

- **Health**: `GET /healthz` answers
  `{"status": "ok", "database": "ok"}` when the database answers.
- **Metrics**: `GET /metrics` renders Prometheus text counters:
  `claimward_http_requests_total` by method and status, request
  duration, `claimward_database_up` and the database schema
  version, `claimward_process_uptime_seconds`, and unexpected
  errors as `claimward_unexpected_errors_by_type_total` by
  exception type only.
- **Local error tracking**: the last 50 unexpected errors are
  kept in the process (time, method, path with record ids
  redacted, exception type) and written to the structured JSON
  log (structlog) alongside startup and each request's method,
  path and status — with no external service, and no exception
  message, form contents, or record name, so no contractor data
  leaves the machine. Counters and recent errors live in memory
  and reset when the process restarts; the JSON log is what
  survives if it is kept. An unexpected error answers a named
  500 instead of dropping the connection, and the operator sees
  it in the counter and the log.
Program text, including every refusal, is in English. Arabic entered
as data — names, descriptions, and other record text — still works
and is shown as entered, and figures stay left-to-right isolated so
surrounding text cannot reorder a number, a negative one above all.
