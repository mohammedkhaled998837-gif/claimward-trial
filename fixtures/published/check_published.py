"""Check a re-retrieved published BOQ file (see README.md beside
this file) against the importer, without importing anything.

Usage: python3 fixtures/published/check_published.py <file.xlsx>
Prints rows read, hard errors and user decisions by kind, the stated
totals found, and the items total.  Not a program module.
"""

import hashlib
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from claimward.importing import parse_boq  # noqa: E402


def main(path):
    data = Path(path).read_bytes()
    print("sha256", hashlib.sha256(data).hexdigest(), "bytes", len(data))
    rows, errors, info = parse_boq(Path(path).name, data)
    print("rows", len(rows), "errors", len(errors),
          "header_line", info.get("header_line"),
          "stated_totals", info.get("stated_totals"))
    print(Counter(e.get("decision", "hard") for e in errors))
    for error in errors:
        print(error["row"], error.get("decision", "HARD"),
              error["message"][:120])
    print("items_total", sum(r["qty"] * r["rate"] for r in rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
