"""Every register the script unification touched, from the screen.

The unification refactor (twin registers and shared entry fields)
broke ten tests in three registers.  This audit exercises every
register it touched -- each page register plus the registers whose
store alone was touched -- the way the engineer uses it: create an
entry from the screen form, correct it from the entry card (or run
its workflow action where the register is a state machine instead
of a correctable record), cancel or withdraw it with a reason, and
restore it.  A 500, a refused create, or a missing cancel/restore
form fails the audit for that register by name.

Named exceptions, by design and not by the refactor: a fixed
preliminaries item, a completion-extension decision, a cash-flow
forecast and a cost position are snapshots/decisions with no
correct form; they are created, cancelled and restored here, and
the time-related preliminaries correction is exercised separately.
Defects are certified only after withdraw/restore, because
certification closes the entry.
"""

import html
import html.parser
import json
import re
import sqlite3
import threading
import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

TOUCHED_PAGE_SLUGS = (
    "acceleration-proposals accommodation-inspection advance-forecast advance-use alcohol-drugs "
    "area-activities area-permits arms-ammunition avoidable-costs award-rejections bank-audits "
    "bank-sanctions beneficial-ownership bid-exchange-rates blasting cesmp-compliance child-labor "
    "claim-calendar code-of-conduct commencement commissions community-liaison compensation-events "
    "completion-requests contract-documents contract-exchange-rates cost-codes currency-proportions "
    "cyber-security defects disorderly-conduct disputes dust-control early-warnings earned-value "
    "employer-insurance employment-records environment environmentalist ethics-requirements "
    "extraction-areas forced-labor frustration-events grievances grievances-metric handover-documents "
    "health-safety health-services incident-notifications index-corrections induction-training "
    "insurance-alterations insurance-conditions interpretation-queries key-personnel labor-conditions "
    "landowner-agreements language-law ld-forecast ld-overpayments loan-suspensions local-labor "
    "meetings misprocurement non-discrimination non-project-incidents ordered-delays "
    "other-contractors personnel-leave personnel-training pest-nuisance pm-communications "
    "preliminaries procurement program-reports progress-es-metrics project-vehicle-incidents qc-tests "
    "rate-adjustment-cap rate-breakdowns regulator-interactions repairs repatriation "
    "retention-forecast retention-substitutions risk-events road-safety sanctioned-participation "
    "seash-compliance sectional-completion securities sensitization-training signage site-access "
    "site-data site-findings site-property sociologist spill-cleanups staff-facilities stakeholders "
    "subcontract-approvals suppliers tax-adjustments tender-bids termination-payments terminations "
    "toolbox-talks transmittals unpriced-items unresolved-es-issues value-engineering "
    "variation-decisions variation-programs variation-quotations variation-rates vehicle-condition "
    "wastage waste-management water-supply work-permits worker-accommodations worker-ppe "
    "workers-organizations "
).split()

STORE_ONLY_SLUGS = (
    "dayworks defect-checks defect-tests design-parts foreign-personnel materials plant-hire "
    "quarry-relocation safety-officer temporary-works adjudicator extensions measure-book "
    "mobilization purchase-orders rate-variance site-possession site-security cash-flow-forecasts "
).split()

NO_CORRECT_BY_DESIGN = {"preliminaries", "extensions", "cash-flow-forecasts"}


class FormParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms = []
        self.cur = None
        self.select = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            self.cur = {"action": a.get("action", ""), "method": a.get("method", "get").lower(), "fields": []}
            self.forms.append(self.cur)
        elif self.cur is not None and tag == "input":
            self.cur["fields"].append(
                {
                    "name": a.get("name", ""),
                    "type": a.get("type", "text"),
                    "value": a.get("value", ""),
                    "required": "required" in a,
                }
            )
        elif self.cur is not None and tag == "select":
            self.select = {"name": a.get("name", ""), "type": "select", "options": [], "required": "required" in a}
            self.cur["fields"].append(self.select)
        elif self.select is not None and tag == "option":
            self.select["options"].append(a.get("value", ""))
        elif self.cur is not None and tag == "textarea":
            self.cur["fields"].append(
                {"name": a.get("name", ""), "type": "textarea", "value": "", "required": "required" in a}
            )

    def handle_endtag(self, tag):
        if tag == "form":
            self.cur = None
        if tag == "select":
            self.select = None


def parse_forms(body):
    # Feed only the form blocks to the parser: register pages carry
    # the whole navigation and entry cards around the forms, and
    # parsing all of it for every register dominated the guard's
    # remaining time.  The parser only ever records what is inside
    # a form, so the forms found are the same.
    blocks = re.findall(r"<form\b.*?</form>", body, flags=re.S | re.I)
    p = FormParser()
    p.feed("".join(blocks) if blocks else body)
    return p.forms


def text_of(payload):
    t = re.sub(r"<(style|script)[^>]*>.*?</\1>", " ", payload.decode("utf-8", "replace"), flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return html.unescape(re.sub(r"\s+", " ", t).strip())


def error_text_of(payload):
    # The refused-entry page carries a send-again form with every
    # typed field as a label; those labels are not the error.  The
    # crawler reads the error message only and takes its fields
    # from the original page, never from the send-again form.
    body = payload.decode("utf-8", "replace")
    body = re.sub(r"<h2>اللي كتبته لسه هنا.*?</form>", " ", body, flags=re.S)
    return text_of(body.encode("utf-8"))


def guess(name, tweak=False):
    n = name.lower()
    if n in ("reference", "code", "ref", "number", "serial"):
        return "AUD-3337"
    if "reference" in n or n.endswith("_ref"):
        return "AUD-3337"
    if n in ("boq_code", "boq_item", "item_code", "blocked_items"):
        return "A"
    if n in ("visa_expiry", "permit_expiry", "revised_completion_date", "new_completion_date", "new_intended_date"):
        return "2028-06-30"
    if n in (
        "on_hire",
        "visa_issued",
        "permit_issued",
        "visa_applied",
        "permit_applied",
        "assistance_requested",
        "assistance_given",
    ):
        return "2027-01-05"
    if n == "as_of":
        return "2027-02-10"
    if n in ("off_hire",):
        return "2027-12-31"
    if "cost" in n or "commitments" in n:
        return "1000"
    if n == "payment_terms_days" and tweak:
        return "6"
    if n in ("pv", "ev", "ac"):
        return "1000"
    if n in ("from_currency", "payment_currency"):
        return "USD"
    if "coefficient" in n:
        return "1.05"
    if n == "minimum_age":
        return "15"
    if n in ("age_years", "sea_age", "age"):
        return "17"
    if n == "capacity":
        return "50"
    if n in ("labor_amount", "materials_amount", "equipment_amount", "other_amount"):
        return "250"
    if n in ("index_name", "language", "origin_country", "country", "personnel", "deduction_conditions"):
        return "audit entry text 3337"
    if n in ("base_index", "original_index"):
        return "100"
    if n == "corrected_index":
        return "110"
    if "qty" in n or "quantity" in n:
        return "5"
    if n == "number_received":
        return "3"
    if "email" in n:
        return "audit@example.com"
    if "phone" in n or "mobile" in n:
        return "01000000000"
    if "percent" in n or "pct" in n or "percentage" in n:
        return "50" if "pcc" in n else "5"
    if "currency" in n:
        return "EGP"
    if any(k in n for k in ("period_from", "period_start", "schedule_start", "delayed_from")):
        return "2027-01-05"
    if n == "period_end":
        return "2027-02-28"
    if any(k in n for k in ("period_to", "schedule_end")):
        return "2027-12-31"
    if "period" in n and "workers" not in n or n == "month" or n.endswith("_month"):
        return "2027-02"
    if "year" in n:
        return "2027"
    if (
        "date" in n
        or n.endswith("_on")
        or n.endswith("_at")
        or n.endswith("_deadline")
        or n.endswith("_due")
        or n.startswith("actual_")
        or n
        in (
            "from",
            "to",
            "start",
            "end",
            "deadline",
            "expiry",
            "required_on_site",
            "delivered_on",
            "talk_dates",
            "event_dates",
        )
    ):
        if any(
            k in n
            for k in (
                "start",
                "commenc",
                "begin",
                "from",
                "effective",
                "issue",
                "submitted",
                "received",
                "notified",
                "recorded",
                "determined",
                "determination",
                "event",
                "incident",
                "occurred",
                "inspection",
                "visit",
                "meeting",
            )
        ):
            return "2027-01-05"
        if any(k in n for k in ("end", "expir", "completion", "finish", "due", "deadline", "to_", "until", "valid")):
            return "2027-12-31"
        return "2027-02-10"
    if any(
        k in n
        for k in (
            "talks",
            "events",
            "attendees",
            "people_met",
            "warnings",
            "complaints",
            "bowsers",
            "waterings",
            "housed",
            "skilled",
            "treatments",
            "diagnoses",
            "liaison_persons",
            "number_",
            "_count",
            "days",
            "hours",
            "months",
            "weeks",
            "quantity",
            "qty",
            "workers",
            "inspections",
        )
    ):
        return "5"
    if "pct" in n or "percent" in n or "percentage" in n:
        return "5"
    if any(
        k in n
        for k in (
            "amount",
            "cost",
            "price",
            "value",
            "money",
            "balance",
            "total",
            "sum",
            "fee",
            "wage",
            "salary",
            "payment",
            "claim",
            "budget",
            "limit",
            "cap",
            "rate",
            "deduction",
            "retention",
            "advance",
            "damages",
            "compensation",
            "fine",
            "penalty",
            "gross",
            "net",
            "premium",
            "expected",
            "manual",
            "actual",
            "committed",
            "work_done",
            "materials_ordered",
            "work_not_completed",
            "lifecycle",
            "difference",
            "index",
            "recovery",
        )
    ):
        return "1000"
    if any(
        k in n
        for k in (
            "qty",
            "quantity",
            "hours",
            "days",
            "count",
            "number_of",
            "workers",
            "personnel",
            "months",
            "weeks",
            "area",
            "length",
            "weight",
            "score",
            "age",
            "duration",
            "distance",
            "volume",
            "size",
            "capacity",
            "depth",
            "width",
            "height",
            "temperature",
            "level",
            "ratio",
            "index",
            "factor",
            "multiplier",
            "days_worked",
            "inspections",
        )
    ):
        return "5"
    if n == "rate":
        return "50"
    if n == "reason":
        return "audit correction reason 3337"
    return "audit corrected text 3337" if tweak else "audit entry text 3337"


def fill(form, tweak=False):
    data = {}
    for f in form["fields"]:
        name = f["name"]
        if not name or name == "csrf_token":
            continue
        if f["type"] == "hidden":
            data[name] = f.get("value", "")
            continue
        if f["type"] == "checkbox":
            continue
        if f["type"] == "select":
            opts = [o for o in f["options"] if o]
            data[name] = opts[0] if opts else ""
            continue
        if f["type"] in ("submit", "button", "file"):
            continue
        data[name] = guess(name, tweak)
    return data


_TEMPLATE = None
_TEMPLATE_LOCK = threading.Lock()


def reset_template():
    """Drop the built template, closing its connection explicitly.

    The next context rebuilds it.  Copies already opened keep
    their own databases and are unaffected.
    """
    global _TEMPLATE
    with _TEMPLATE_LOCK:
        old, _TEMPLATE = _TEMPLATE, None
    if old is not None:
        old[0].close()


def _build_template():
    """One fully built context (schema, migrations, contract, BOQ).

    Every audit context copies this template with the SQLite
    backup API instead of rebuilding it: 143 registers used to
    pay the full build each, which made this guard the slowest
    file in the suite.  The template itself is never mutated;
    each copy is an isolated database.
    """
    store = Store(":memory:")
    app = App(store)
    form = {k: v for k, v in CONTRACT_FORM.items()}
    form.setdefault("csrf_token", [app.csrf_token])
    st, _, pl, hd = app.handle("POST", "/contracts", form, None)
    assert st == 303, text_of(pl)
    cid = int(hd["Location"].rsplit("/", 1)[1])
    form = {"csrf_token": [app.csrf_token], "encoding": ["utf-8"]}
    app.handle("POST", f"/contracts/{cid}/import-boq", form, {"boq_file": ("boq.csv", BOQ_CSV)})
    form = {"csrf_token": [app.csrf_token], "preview_id": ["1"]}
    app.handle("POST", f"/contracts/{cid}/import-boq/confirm", form, None)
    return store, cid


class Ctx:
    def __init__(self):
        global _TEMPLATE
        # Concurrent first contexts must build the template once:
        # without the lock every racing thread paid the full
        # schema + migrations build the copy exists to avoid.
        with _TEMPLATE_LOCK:
            if _TEMPLATE is None:
                _TEMPLATE = _build_template()
            template_store, self.cid = _TEMPLATE
            # The copy is taken under the same lock, so a reset
            # can never close the template mid-backup.
            conn = sqlite3.connect(":memory:", check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA busy_timeout = 10000")
            template_store.conn.backup(conn)
        self.store = object.__new__(Store)
        self.store.path = ":memory:"
        self.store._write_lock = threading.RLock()
        self.store._guard_local = threading.local()
        self.store.conn = conn
        self.app = App(self.store)
        self._closed = False

    def close(self):
        """Close this copy only; the template stays open. Idempotent."""
        if not self._closed:
            self._closed = True
            self.store.close()

    def post(self, path, data):
        form = {k: [v] for k, v in data.items()}
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)


def repair(data, form, err, tried):
    """Mutate data based on error text; return description or None."""
    fields = {f["name"]: f for f in form["fields"] if f["name"]}
    low = err
    m = re.search(r"([a-z][a-z0-9_]*) [0-9]+ does not match the ([0-9]+) days", low)
    if m and m.group(1) in fields:
        data[m.group(1)] = m.group(2)
        return f"match {m.group(1)}"
    if "is not a recorded" in low:
        names = [f for f in fields if "event" in f and data.get(f)]
        for w in names:
            data[w] = ""
        if names:
            return f"clear {names}"
    if "assistance dates named" in low:
        names = [f for f in fields if f.startswith("assistance_") and f != "assistance_state" and data.get(f)]
        for w in names:
            data[w] = ""
        return f"clear {names}"
    if "is not 'YYYY-MM = amount'" in low and "lines" in fields:
        data["lines"] = "2027-02 = 1000"
        return "lines forecast"
    if "category | resource" in low and "lines" in fields:
        data["lines"] = "labour | crew | day | 2 | 100"
        return "lines dayworks"
    m = re.search(r"([a-z][a-z0-9_]*) [0-9-]+ is not after ([a-z][a-z0-9_]*)", low)
    if m and m.group(1) in fields:
        data[m.group(1)] = "2028-06-30"
        return f"after {m.group(1)}"
    m = re.search(r"([a-z][a-z0-9_]*) .* is not a YYYY-MM-DD date", low)
    if m and m.group(1) in fields:
        data[m.group(1)] = "2027-02-10"
        return f"date {m.group(1)}"
    if "needs borrower action not taken" in low and "borrower_action" in fields:
        opts = [o for o in fields["borrower_action"].get("options", []) if "not" in o]
        if opts:
            data["borrower_action"] = opts[0]
            return "borrower not taken"
    for phrase in (
        "is written but",
        "belongs only",
        "does not belong",
        "named but",
        "named on",
        "cannot stand",
        "is written for",
        "belongs to",
        "only recorded for",
    ):
        if phrase in low:
            prefix = low.split(phrase)[0]
            names = [f for f in fields if re.search(r"\b" + re.escape(f) + r"\b", prefix) and data.get(f)]
            if names:
                for w in names:
                    data[w] = ""
                return f"clear {names}"
    m = re.search(r"only [a-z ]+ carries ([a-z0-9_]+)(?: or ([a-z0-9_]+))?", low)
    if m:
        names = [g for g in m.groups() if g in fields and data.get(g)]
        if names:
            for w in names:
                data[w] = ""
            return f"clear {names}"
    m = re.search(
        r"([a-z][a-z0-9_]*(?:/[a-z][a-z0-9_]*)*) (?:is written but|named but|named on|belongs only|belongs to|does not belong|cannot stand|is written for)",
        low,
    )
    if m:
        names = [w for w in m.group(1).split("/") if w in fields and data.get(w)]
        if names:
            for w in names:
                data[w] = ""
            return f"clear {names}"
    m = re.search(r"([a-z][a-z0-9_]*) must be above 0 and at most 1", low)
    if m and m.group(1) in fields:
        data[m.group(1)] = "0.5"
        return f"coef {m.group(1)}"
    m = re.search(r"([a-z][a-z0-9_]*) [0-9.]+ is below ([0-9.]+)", low)
    if m and m.group(1) in fields:
        data[m.group(1)] = str(int(float(m.group(2))) + 20)
        return f"raise {m.group(1)}"
    m = re.search(r"([a-z][a-z0-9_]*) must stay blank", low)
    if m and m.group(1) in fields and data.get(m.group(1)):
        data[m.group(1)] = ""
        return f"clear {m.group(1)}"
    m = re.search(r"([a-z][a-z0-9_]*): not a plain number", low)
    if m and m.group(1) in fields:
        data[m.group(1)] = "1000"
        return f"number {m.group(1)}"
    m = re.search(r"([a-z][a-z0-9_]*): invalid date", low)
    if m and m.group(1) in fields:
        data[m.group(1)] = "2027-02-10"
        return f"date {m.group(1)}"
    m = re.search(r"([a-z][a-z0-9_]*) [0-9-]+ is (before|after) ([a-z][a-z0-9_]*) ([0-9-]+)", low)
    if m and m.group(1) in fields:
        data[m.group(1)] = "2028-06-15" if m.group(2) == "before" else "2026-01-02"
        return f"date-order {m.group(1)}"
    m = re.search(r"([a-z][a-z0-9_]*) (?:is )?only (?:when|for|if|with)", low)
    if m and m.group(1) in fields and data.get(m.group(1)):
        data[m.group(1)] = ""
        return f"clear-only {m.group(1)}"
    # carries no X, Y or Z
    m = re.search(r"carries no ([a-z0-9_, ]+?)(?: text|;| —| - |\.|\(|$)", low)
    if m:
        names = [w for w in re.split(r"[,\s]+", m.group(1)) if w in fields and data.get(w)]
        # also 'or' separated
        names = [w for w in re.findall(r"[a-z][a-z0-9_]+", m.group(1)) if w in fields and data.get(w)]
        if names:
            for w in names:
                data[w] = ""
            return f"clear {names}"
    # X must be blank / must be empty
    m = re.search(r"([a-z][a-z0-9_]*) must be (?:blank|empty)", low)
    if m and m.group(1) in fields and data.get(m.group(1)):
        data[m.group(1)] = ""
        return f"clear {m.group(1)}"
    # date ordering: A ... before/after B
    m = re.search(r"([a-z][a-z0-9_]*) ([0-9-]+) is (before|after) ([a-z][a-z0-9_]*)", low)
    if m and m.group(1) in fields:
        data[m.group(1)] = "2027-06-15" if m.group(3) == "before" else "2027-01-02"
        return f"date-order {m.group(1)}"
    # required field named
    for pat in (
        r"([a-z][a-z0-9_]*) is required",
        r"requires (?:the )?([a-z][a-z0-9_]*)",
        r"([a-z][a-z0-9_]*) required",
        r"([a-z][a-z0-9_]*) must be (?:chosen|selected|entered|written|given|provided)",
    ):
        m = re.search(pat, low)
        if m and m.group(1) in fields:
            f = fields[m.group(1)]
            if f["type"] == "select":
                opts = [o for o in f["options"] if o]
                cur = data.get(m.group(1), "")
                nxt = [o for o in opts if o != cur]
                if nxt:
                    data[m.group(1)] = nxt[0]
                    return f"flip {m.group(1)}->{nxt[0]}"
            elif not data.get(m.group(1)):
                data[m.group(1)] = guess(m.group(1))
                return f"fill {m.group(1)}"
    # not a date/amount/number
    m = re.search(r"([a-z][a-z0-9_]*) '[^']*' is not an? ([a-z ]+?)(?: —| - |\.)", low)
    if m and m.group(1) in fields:
        kind = m.group(2)
        if "date" in kind:
            data[m.group(1)] = "2027-02-10"
        elif "period" in kind or "month" in kind:
            data[m.group(1)] = "2027-02"
        else:
            data[m.group(1)] = "1000"
        return f"type {m.group(1)}"
    # must be positive / greater / less / at most / at least / between
    m = re.search(
        r"([a-z][a-z0-9_]*) [^\.]{0,60}?(positive|greater than|more than|at least|at most|less than|not exceed|exceeds|between)",
        low,
    )
    if m and m.group(1) in fields and fields[m.group(1)]["type"] != "select":
        data[m.group(1)] = "1" if m.group(2) in ("at most", "less than", "not exceed", "exceeds") else "10000"
        return f"range {m.group(1)}"
    # flip a select named in error
    for name, f in fields.items():
        if f["type"] == "select" and name in low:
            opts = [o for o in f["options"] if o]
            cur = data.get(name, "")
            idx = opts.index(cur) if cur in opts else -1
            for step in range(1, len(opts) + 1):
                cand = opts[(idx + step) % len(opts)]
                key = (name, cand)
                if key not in tried:
                    tried.add(key)
                    data[name] = cand
                    return f"flip {name}->{cand}"
    return None


def submit(ctx, form, tweak=False, label="", page=None):
    data = fill(form, tweak)
    tried = set()
    seen = set()
    last = ""
    for attempt in range(40):
        if page is not None:
            # Fields come from the original page on every attempt,
            # never from the send-again form on an error page.
            st, _, pl, _ = ctx.get(page)
            if st == 200:
                fresh = [f for f in parse_forms(pl.decode()) if f["method"] == "post" and f["action"] == form["action"]]
                if fresh:
                    form = fresh[0]
                    names = {f["name"] for f in form["fields"]}
                    data = {**fill(form, tweak), **{k: v for k, v in data.items() if k in names}}
        st, _, pl, hd = ctx.post(form["action"], data)
        if st == 303:
            return True, attempt, data, ""
        err = error_text_of(pl)
        last = f"{st}: {err[:300]}"
        if st >= 500:
            return False, attempt, data, last
        state = json.dumps(data, sort_keys=True)
        if state in seen:
            # force flip first select
            flipped = False
            for f in form["fields"]:
                if f["type"] == "select":
                    opts = [o for o in f["options"] if o]
                    for o in opts:
                        if (f["name"], o) not in tried and data.get(f["name"]) != o:
                            tried.add((f["name"], o))
                            data[f["name"]] = o
                            flipped = True
                            break
                if flipped:
                    break
            if not flipped:
                return False, attempt, data, last + " [cycle]"
            continue
        seen.add(state)
        how = repair(data, form, err, tried)
        if not how:
            return False, attempt, data, last + " [no-repair]"
    return False, 40, data, last + " [exhausted]"


def audit_page(slug):
    ctx = Ctx()
    try:
        return _audit_page(ctx, slug)
    finally:
        # Every path closes its copy, not only the success path:
        # the early returns used to leave each register's
        # in-memory database to the garbage collector.
        ctx.close()


def _audit_page(ctx, slug):
    path = f"/contracts/{ctx.cid}/{slug}"
    st, _, pl, _ = ctx.get(path)
    if st != 200:
        return slug, f"GET {st}: {text_of(pl)[:200]}"
    forms = parse_forms(pl.decode())
    posts = [f for f in forms if f["method"] == "post"]
    creates = [f for f in posts if f["action"] == path]
    if not creates:
        creates = [
            f
            for f in posts
            if f["action"].startswith(f"/contracts/{ctx.cid}/")
            and "import" not in f["action"]
            and "search" not in f["action"]
        ]
    if not creates:
        return slug, f"NO-CREATE-FORM posts={[f['action'] for f in posts]}"
    form = creates[0]
    ok, att, data, err = submit(ctx, form, label="create", page=path)
    if not ok:
        return slug, f"CREATE-FAIL att={att} {err} data={data}"
    # correct
    st, _, pl, _ = ctx.get(path)
    forms = parse_forms(pl.decode())
    correct = [f for f in forms if f["action"].endswith("/correct")]
    notes = []
    if correct:
        ok, att, data2, err = submit(ctx, correct[0], tweak=True, label="correct", page=path)
        if not ok:
            acts = [
                f
                for f in forms
                if f["method"] == "post"
                and not re.search(r"/(cancel|withdraw|restore|correct)$", f["action"])
                and not f["action"].startswith("/contracts/")
                and "withdraw" not in f["action"]
            ]
            for a in acts:
                aok, _, _, _ = submit(ctx, a, tweak=True, label="pre", page=path)
                if aok:
                    st, _, pl, _ = ctx.get(path)
                    forms2 = parse_forms(pl.decode())
                    corr2 = [f for f in forms2 if f["action"].endswith("/correct")]
                    if corr2:
                        ok, att, data2, err = submit(ctx, corr2[0], tweak=True, label="correct2", page=path)
                    if ok:
                        break
        notes.append("correct-ok" if ok else f"CORRECT-FAIL att={att} {err} data={data2}")
    else:
        acts = (
            []
            if slug == "defects"
            else [
                f
                for f in forms
                if f["method"] == "post"
                and not re.search(r"/(cancel|withdraw|restore)$", f["action"])
                and not f["action"].startswith("/contracts/")
            ]
        )
        if acts:
            ok, att, _, err = submit(ctx, acts[0], tweak=True, label="action", page=path)
            notes.append(
                f"action-ok({acts[0]['action'].rsplit('/', 1)[1]})"
                if ok
                else f"ACTION-FAIL({acts[0]['action']}) att={att} {err}"
            )
        else:
            notes.append("NO-CORRECT-FORM " + str([f["action"] for f in forms if f["method"] == "post"]))
    # cancel/withdraw then restore
    st, _, pl, _ = ctx.get(path)
    forms = parse_forms(pl.decode())
    cancel = [f for f in forms if re.search(r"/(cancel|withdraw)$", f["action"])]
    if cancel:
        ok, att, _, err = submit(ctx, cancel[0], label="cancel", page=path)
        notes.append("cancel-ok" if ok else f"CANCEL-FAIL {err}")
        st, _, pl, _ = ctx.get(path)
        forms = parse_forms(pl.decode())
        restore = [f for f in forms if f["action"].endswith("/restore")]
        if restore:
            ok, att, _, err = submit(ctx, restore[0], label="restore", page=path)
            notes.append("restore-ok" if ok else f"RESTORE-FAIL {err}")
        else:
            notes.append("NO-RESTORE-FORM")
    else:
        notes.append("NO-CANCEL-FORM")
    return slug, "create-ok " + " ".join(notes)


class DedupRegistersAudit3337Test(unittest.TestCase):
    def audit(self, slugs):
        for slug in slugs:
            with self.subTest(register=slug):
                _, result = audit_page(slug)
                self.assertTrue(result.startswith("create-ok"), result)
                self.assertIn("cancel-ok restore-ok", result)
                if slug not in NO_CORRECT_BY_DESIGN and slug != "defects":
                    self.assertTrue("correct-ok" in result or "action-ok" in result, result)

    def test_touched_page_registers_first_half(self):
        self.audit(TOUCHED_PAGE_SLUGS[:62])

    def test_touched_page_registers_second_half(self):
        self.audit(TOUCHED_PAGE_SLUGS[62:])

    def test_store_only_registers(self):
        self.audit(STORE_ONLY_SLUGS)

    def test_defects_withdraw_restore_then_certify(self):
        ctx = Ctx()
        path = f"/contracts/{ctx.cid}/defects"
        _, _, payload, _ = ctx.get(path)
        create = [f for f in parse_forms(payload.decode()) if f["action"] == path][0]
        self.assertTrue(submit(ctx, create)[0])
        _, _, payload, _ = ctx.get(path)
        forms = parse_forms(payload.decode())
        withdraw = [f for f in forms if f["action"].endswith("/withdraw")][0]
        self.assertTrue(submit(ctx, withdraw)[0])
        _, _, payload, _ = ctx.get(path)
        forms = parse_forms(payload.decode())
        restore = [f for f in forms if f["action"].endswith("/restore")][0]
        self.assertTrue(submit(ctx, restore)[0])
        _, _, payload, _ = ctx.get(path)
        forms = parse_forms(payload.decode())
        certify = [f for f in forms if f["action"].endswith("/certify")][0]
        self.assertTrue(submit(ctx, certify, tweak=True)[0])
        ctx.store.close()

    def test_time_related_preliminaries_correction(self):
        ctx = Ctx()
        path = f"/contracts/{ctx.cid}/preliminaries"
        data = {
            "reference": "AUD-T",
            "description": "site staff",
            "kind": "time_related",
            "amount": "1000",
            "total_days": "100",
            "elapsed_days": "10",
        }
        self.assertEqual(ctx.post(path, data)[0], 303)
        _, _, payload, _ = ctx.get(path)
        forms = parse_forms(payload.decode())
        correct = [f for f in forms if f["action"].endswith("/correct")][0]
        self.assertTrue(submit(ctx, correct, tweak=True)[0])
        ctx.store.close()

    def test_cost_position_snapshot_create_cancel_restore(self):
        ctx = Ctx()
        path = f"/contracts/{ctx.cid}/cash-flow-forecasts"
        _, _, payload, _ = ctx.get(path)
        forms = parse_forms(payload.decode())
        create = [f for f in forms if f["action"].endswith("/cost-positions")][0]
        self.assertTrue(submit(ctx, create)[0])
        for action in ("cancel", "restore"):
            _, _, payload, _ = ctx.get(path)
            forms = parse_forms(payload.decode())
            form = [f for f in forms if "/cost-positions/" in f["action"] and f["action"].endswith("/" + action)][0]
            self.assertTrue(submit(ctx, form)[0], action)
        ctx.store.close()

    def test_monthly_progress_create_from_program_reports(self):
        ctx = Ctx()
        path = f"/contracts/{ctx.cid}/program-reports"
        _, _, payload, _ = ctx.get(path)
        forms = parse_forms(payload.decode())
        progress = [f for f in forms if f["action"].endswith("/progress")][0]
        self.assertTrue(submit(ctx, progress)[0])
        ctx.store.close()


if __name__ == "__main__":
    unittest.main()
