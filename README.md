# Claimward — monthly payment claims

Claimward is the contractor's technical-office program for the monthly
payment claim to the owner: BOQ import from Excel, item-by-item measured
quantities, approved variation orders, previous/current/cumulative with
retention, advance-payment recovery and delay damages, the claim pack
with measurement sheets, the owner's consultant's deduction recorded
with its amount and reason — the next claim starts from **certified**,
not claimed — and the final claim at project end.

It is one local process on the technical-office machine. Money is
`Decimal` end to end and stored as TEXT in a single SQLite file, so no
float ever touches an amount. There is no external server or cloud
account: the data stays on the machine, and the backup is the database
file itself. Every screen is an Arabic right-to-left document with
figures isolated left-to-right; this README and the topic chapters in
[`docs/`](docs/README.md) are in English, and the full Arabic text is
in [`docs/README.ar.md`](docs/README.ar.md).

## Install and run

Python 3.10 or newer is required (CI checks 3.10, 3.11 and 3.12).
On Linux, from the program folder:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock
.venv/bin/python -m claimward
```

On Windows:

```bat
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.lock
.venv\Scripts\python -m claimward
```

Then open <http://127.0.0.1:8762>. The SQLite database is created on
first run. Override the port with `CLAIMWARD_PORT`, the bind interface
with `CLAIMWARD_HOST`, and the database path with `CLAIMWARD_DB`
(default `claimward.db` in the working folder); all three are
documented in `.env.example`. A bad port, a bad host, or a port
already in use is refused by name before the database is opened.
Installed as a package, `claimward --help` prints usage and
`claimward --version` prints the version, starting nothing.

Other ways to run it:

- **Docker Compose**: `docker compose up --build`, then open the same
  address. The database lives on the `/data` volume.
- **Devcontainer**: open the folder in an editor that supports
  devcontainers; `.devcontainer/devcontainer.json` prepares Python
  3.12, installs `requirements.lock` and `requirements-dev.lock` into
  `.venv`, and forwards port 8762.
- **Development and tests**: the full-test environment installs both
  locks together:

  ```bash
  .venv/bin/pip install -r requirements.lock -r requirements-dev.lock
  ```

Operator signals: `GET /healthz` answers
`{"status": "ok", "database": "ok"}` when the database answers, and
`GET /metrics` renders Prometheus counters. Error tracking is local
to the process — the last 50 unexpected errors, exception type only —
with no external service. Details:
[`docs/architecture-and-observability.md`](docs/architecture-and-observability.md)
and [`docs/setup-and-running.md`](docs/setup-and-running.md).

### Dependencies, audit and updates

The non-stdlib dependencies are pinned in `requirements.lock` from
PyPI: `openpyxl==3.1.5` for reading `.xlsx` and `structlog==26.1.0`
for structured JSON logs. Development and test tools are pinned in
`requirements-dev.lock`, which also carries every runtime pin at the
same version, and `uv.lock` is checked with `uv lock --check`.
`pyproject.toml` declares the package. CI runs
`pip-audit -r requirements.lock` on every change. Dependabot watches
pip and GitHub Actions weekly; its proposals are not applied
automatically — they are reviewed and pass CI first. The full
chapter: [`docs/setup-and-running.md`](docs/setup-and-running.md).

## The engineer's month

One month, start to finish. The numbers below are the hand-computed
fixture project in [`fixtures/`](fixtures/README.md): an 8-item BOQ
totalling **5,965,638.25 EGP**, retention 5%, advance 10% of the
original contract price (**596,563.83 EGP**) recovered at 10% of each
certified gross, delay damages 3,000.00 EGP/day capped at 10% of the
original contract price. These are that contract's named settings,
typed from its signed contract — never program defaults. Every
figure was computed by hand first; the program must match it to the
piastre.

1. **Set up the contract once.** Name, owner, consultant, currency,
   rule set, contract value, retention percent and release, defects
   liability period, payment due days, advance and its recovery,
   delay damages and cap, completion date, re-rating rule, rounding
   rule, fiscal-year start month, current engineer — all from the
   signed contract. The program proposes no value and hides no
   default: what you have not chosen is asked for, and the contract
   page shows every setting back as entered.
2. **Import the BOQ** from `.xlsx` or `.csv` with columns
   `item_code, description_ar, description_en, unit, boq_quantity,
   rate`. You see a preview and every error at once with its row
   number before anything is saved; a file with an error imports
   **0** items and says so. The clean fixture BOQ imports 8 items
   and shows the total to check against the contract price:
   85,500.00 + 27,150.00 + 342,090.00 + 2,079,180.00 +
   2,388,766.25 + 368,192.00 + 444,840.00 + 229,920.00 =
   **5,965,638.25 EGP**.
3. **Measure the month.** Current or cumulative quantity per item
   (the program computes the other), from the screen or a
   measurement file, with measurement sheets (location/axis,
   dimensions, count, quantity, date, measurer, notes). A
   measurement file can be checked from the contract page before
   any claim exists: all errors at once with row numbers, **0
   imported**, nothing recorded. An item over its BOQ quantity is
   flagged, never stopped and never capped at the BOQ quantity.
4. **Record variation orders** by number and approval; only an
   approved VO enters the money. In the fixture, VO-01 adds item
   05.01 waterproofing, 800 m2 × 210.75 = **168,600.00 EGP**, and
   the revised contract value becomes **6,134,238.25 EGP**. The
   imported BOQ total never changes when a VO changes a quantity or
   rate; that change lives in the revised contract value.
5. **Calculate.** Previous certified / current / cumulative per
   item, then retention, advance recovery, delay damages and net
   payable, every percentage printed beside its line. Cumulative
   amount per item is cumulative quantity × rate rounded by the
   contract's chosen rounding rule; current is cumulative minus the
   previously certified amount, which stays frozen exactly as
   certified — so a rounding piastre is neither lost nor repeated
   between months. See
   [`docs/cumulative-rounding-and-rate-changes.md`](docs/cumulative-rounding-and-rate-changes.md).
6. **Print and export.** A printable claim page and a CSV export
   with the same figures, labelled **CLAIMED** or **CERTIFIED**,
   with the settings used, retention/advance/damages/withholding
   statements (opening → this claim → closing), the VO summary,
   consultant deductions and measurement sheets with their notes.
   Submitted and certified figures are frozen; the claimed version
   stays retrievable after certification, and reprinting a
   certified claim after later claims reproduces its certified
   figures exactly.
7. **Record the consultant's deduction** with amount and reason.
   The next claim starts from certified, not claimed: in the
   fixture, February plaster is claimed at 1,500 m2, the consultant
   rejects 100 m2 (**18,535.00 EGP**), certified cumulative plaster
   is 1,400 m2, and March measures 950 m2 current (850 new + 100
   rectified and re-claimed) to a cumulative 2,350 m2.
8. **Certify, then get paid.** Record payments against certified
   claims; what is still owed is always named per claim and per
   contract, never a single unexplained remainder.
9. **Close the project** with the final claim: completion
   certificate, delay damages for the late days, and the first half
   of retention released; the second half after the defects
   liability period with all notified defects corrected.

The fixture month by month, hand-computed:

| Claim | Gross current | Retention withheld | Advance recovery | Delay damages | Retention released | Net current |
|---|---:|---:|---:|---:|---:|---:|
| 1 — Jan 2027 | 1,514,869.02 | 75,743.45 | 151,486.90 | 0.00 | 0.00 | **1,287,638.67** |
| 2 — Feb 2027 | 2,524,253.72 | 126,212.69 | 252,425.37 | 0.00 | 0.00 | **2,145,615.66** |
| 3 — Mar 2027 | 2,113,845.41 | 105,692.27 | 192,651.56 | 0.00 | 0.00 | **1,815,501.58** |
| Final — Apr 2027 | 66,747.50 | 0.00 | 0.00 | 27,000.00 | 153,824.21 | **193,571.71** |

Cumulative gross ends at **6,219,715.65 EGP** and cumulative net
paid at **5,442,327.62 EGP** (1,287,638.67 + 2,145,615.66 +
1,815,501.58 + 193,571.71). Claim 2 shows the cumulative-rounding
rule at work: steel cumulative 42.775 t × 36,750.25 =
1,571,991.94375 → 1,571,991.94, claim 1 certified steel
18.275 × 36,750.25 = 671,610.81875 → 671,610.82, so steel current
is 900,381.12 — rounding this month's steel alone
(24.5 × 36,750.25 = 900,381.125) would give 900,381.13 and lose a
piastre. The final claim is 9 days late (completion certificate
2027-04-09 against intended 2027-03-31): 9 × 3,000.00 =
27,000.00 delay damages, cap 596,563.83.

Every other register the month touches — subcontractors, materials
on site, site diary, measurement book, purchases, insurance,
withholdings and the rest — is a chapter in [`docs/`](docs/README.md),
reached from the screen, with its rule and source named.

## Where to read the rest

- [`docs/README.md`](docs/README.md) — index of every topic chapter
  in English, one file per topic: setup, the engineer's month,
  rules and their sources, import safety, subcontractors, price
  adjustment, materials, diary, insurance, final account, backup,
  tests, and every contract register.
- [`docs/README.ar.md`](docs/README.ar.md) — the full Arabic text.
- [`docs/sources.md`](docs/sources.md) — every rule's published
  source; a rule with no source is named as user-determined, never
  invented. The named rule set is the World Bank SPD Small Works
  (September 2025) with FAR clauses where the contract names them.
- [`fixtures/README.md`](fixtures/README.md) — the hand-computed
  fixture project above, file by file, including the dirty files
  and every error they must report.
- [`docs/user-day.md`](docs/user-day.md) — one working day from the
  screen.

## Tests

```bash
.venv/bin/pip install -r requirements.lock -r requirements-dev.lock
.venv/bin/python -m unittest discover -s tests
```

CI runs the full suite on Python 3.10, 3.11 and 3.12 with ruff,
format, mypy strict, duplication, dependency audit and coverage.
What the suite covers is listed in
[`docs/tests.md`](docs/tests.md).
