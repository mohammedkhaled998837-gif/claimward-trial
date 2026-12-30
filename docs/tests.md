# Tests

The test suite uses only the standard-library `unittest` runner. There is no
pytest and no plugin to install: if the program runs, the tests run with the
same interpreter.

## How the tests are split

All tests live in `tests/`, one file per feature or fix, named
`test_<topic>.py` (441 files). A file covers one screen, register, import, or
rule end to end: it builds its own temporary database, drives the program
through its screens or store functions, and checks the numbers against a
hand calculation written in the test. Files do not depend on each other and
can run in any order or alone.

Four files in `tests/` are shared helpers, not tests, and are never collected
on their own: `review_blockers_base.py`, `week_claims.py`,
`week_registers.py`, and `week_site.py` hold fixtures for the full-week
scenarios.

Groups worth knowing by name pattern:

- `test_week*.py` — full-week scenarios: one contract taken from registration
  through monthly claims, variations, corrections, and the final account,
  with every amount calculated by hand first.
- `test_windows*.py` — Windows behaviour: reserved file names, paths, and
  line endings.
- `test_*arabic*.py` — Arabic data stays data: names, notes, Arabic-Indic
  numerals, and Windows-1256 CSV files from Excel.
- Files that read `docs/`, `README.md`, or walk the repository tree guard the
  documentation itself: links resolve, chapters stay product names, and no
  internal work notes enter the repository. Run these after any file move or
  rename:

  ```bash
  grep -rl 'docs/\|README\|rglob' tests/*.py
  ```

## Running everything

```bash
.venv/bin/python -m unittest discover -s tests
```

This is the same suite CI runs, under coverage:

```bash
coverage run -m unittest discover -s tests
coverage report
```

## Running a subset

One file, by module name:

```bash
.venv/bin/python -m unittest tests.test_after_final
```

One test method inside a file:

```bash
.venv/bin/python -m unittest tests.test_after_final.AfterFinalTest.test_workload_counts_defects_deadline
```

Every file whose name matches a pattern:

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_week*.py'
```

Every test whose name contains a word, across all files:

```bash
.venv/bin/python -m unittest discover -s tests -k arabic
```

Add `-v` to any of these to print each test name as it runs. A subset run
that prints `Ran N tests` followed by `OK` passed; `FAILED` lists each
failing test with the expected and actual values.

## What the suite covers

The suite includes the hand-calculated project from the `fixtures/`
files themselves, number by number (three claims and a final account, a
bill-of-quantities overrun item, an approved variation order, a
consultant deduction, delay damages, release of half the retention), a
full hand-calculated year (12 claims in succession, a returned claim and
its reissued version, a parallel FAR contract with a different currency
and rounding, and a quarterly/annual report matching the sum of the
named approved claims), the six import errors, the undo and correction
paths, and the engineer's day through the web routes themselves.
