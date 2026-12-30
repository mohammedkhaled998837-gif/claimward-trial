# Contributing

One commit carries one change, with its tests. A commit that fixes
a defect names the defect it fixes; a commit that only moves or
renames files carries nothing else.

## Checks

Install the pinned dependencies first:

```sh
python -m pip install -r requirements.lock -r requirements-dev.lock
python -m pip check
```

Then run the same checks CI runs:

```sh
uv lock --check
pip-audit -r requirements.lock
ruff check .
ruff format --check .
mypy claimward
pylint --disable=all --enable=duplicate-code claimward
coverage run -m unittest discover -s tests
coverage report
```

CI runs these on Python 3.10, 3.11 and 3.12, then installs the
package into a clean virtual environment outside the repository
and opens the first page. A change is ready when every check
passes on the commit that carries it.
