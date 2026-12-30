"""Site diary: one day, weather, labor, equipment, links.

The diary is the contractor's contemporaneous daily record: the
weather as written, hours work stopped, work done, who and what was
on site (trade/equipment, count, hours each, idle hours).  A diary
day links to the measurement sheets that evidence quantities and to
the delay records (claim events, ordered delays) it supports, so a
rain day, the idle crane and the EOT event are one trail instead of
three memories.  Records and inspection are already the contract's
business (SPD GCC 22.1, progress reporting GCC 30); compensation
events and ordered delays are GCC 46 and GCC 33.

Nothing is invented: no weather threshold, no standard day length,
no productivity rate.  The program only multiplies count x hours
each and subtracts idle hours, all Decimal.  One entry per contract
per date; the same date twice is refused by date.  Correction and
cancel/restore need a written reason and history is preserved.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import parse_decimal
from .store_fields import reason_text, required_field, text_field
from .store_identity import name_too_long

if TYPE_CHECKING:
    from .store import Store

_KINDS = ("labor", "equipment")


_required = required_field


_text = text_field


_reason = reason_text


def _date(fields: dict[str, Any], name: str = "diary_date") -> str:
    # One date rule with the other imports: exactly YYYY-MM-DD or
    # DD/MM/YYYY as Excel on Windows writes it, stored as ISO so
    # the same day in either writing is the same date twice.
    value = _required(fields, name)
    try:
        return parse_date(value, name)
    except ValueError:
        raise ValueError(
            f"رفض — يومية الموقع: {name} {value!r} مش تاريخ YYYY-MM-DD (الصيغ المقبولة YYYY-MM-DD أو DD/MM/YYYY) ومفيش حاجة اتحفظت. {name} {value!r} is not a YYYY-MM-DD date "
            "(accepted formats: YYYY-MM-DD or DD/MM/YYYY) — refused, nothing stored"
        ) from None


def _decimal(raw: str, name: str) -> Decimal:
    # One typed-number rule for every screen: Arabic-Indic digits and
    # separators read as written; exponent, underscore and malformed
    # grouping are refused by name, never silently reinterpreted.
    try:
        return parse_decimal(raw, name)
    except ValueError as exc:
        raise ValueError(f"رفض — يومية الموقع: {exc} ومفيش حاجة اتحفظت. {exc} — refused, nothing stored") from None


def _hours(fields: dict[str, Any], name: str) -> Decimal:
    value = _decimal(_required(fields, name), name)
    if value < 0:
        raise ValueError(
            f"رفض — يومية الموقع: {name} {value} تحت الصفر ومفيش حاجة اتحفظت. {name} {value} is below zero — refused, nothing stored"
        )
    return value


def _resource(kind: str, name: str, count_raw: str, hours_raw: str, idle_raw: str) -> dict[str, Any]:
    if kind not in _KINDS:
        raise ValueError(
            f"رفض — يومية الموقع: resource_kind {kind!r} لازم يختار صراحة labor أو equipment ومفيش حاجة اتحفظت. resource_kind {kind!r} must be chosen explicitly as labor or equipment — refused, nothing stored"
        )
    if not name:
        raise ValueError(
            "رفض — يومية الموقع: resource_name مطلوب ومفيش حاجة اتحفظت. resource_name is required — refused, nothing stored"
        )
    too_long = name_too_long("resource_name", name)
    if too_long:
        raise ValueError(too_long)
    try:
        parsed = parse_decimal(count_raw, "count")
    except ValueError:
        raise ValueError(
            f"رفض — يومية الموقع: count {count_raw!r} مش رقم صحيح ومفيش حاجة اتحفظت. count {count_raw!r} is not a whole number — refused, nothing stored"
        ) from None
    if parsed != parsed.to_integral_value() or parsed <= 0:
        raise ValueError(
            f"رفض — يومية الموقع: count {count_raw!r} لازم يكون رقم صحيح فوق الصفر ومفيش حاجة اتحفظت. count {count_raw!r} must be a whole number above zero — refused, nothing stored"
        )
    count = int(parsed)
    hours_each = _decimal(hours_raw, "hours_each")
    if hours_each <= 0:
        raise ValueError(
            f"رفض — يومية الموقع: hours_each {hours_each} لازم يكون فوق الصفر ومفيش حاجة اتحفظت. hours_each {hours_each} must be above zero — refused, nothing stored"
        )
    idle = _decimal(idle_raw, "idle_hours")
    if idle < 0:
        raise ValueError(
            f"رفض — يومية الموقع: idle_hours {idle} تحت الصفر ومفيش حاجة اتحفظت. idle_hours {idle} is below zero — refused, nothing stored"
        )
    gross = Decimal(count) * hours_each
    if idle > gross:
        raise ValueError(
            f"رفض — يومية الموقع: idle_hours {idle} لـ{name} أكبر من الإجمالي count x hours_each ({count} x {hours_each} = {gross}) ومفيش حاجة اتحفظت. idle_hours {idle} for {name} is more than count x hours_each "
            f"({count} x {hours_each} = {gross}) — refused, nothing stored"
        )
    return {
        "kind": kind,
        "name": name,
        "count": count,
        "hours_each": str(hours_each),
        "idle_hours": str(idle),
        "gross_hours": gross,
        "productive_hours": gross - idle,
    }


def _resources_from_text(raw: str) -> list[dict[str, Any]]:
    lines = [line.strip() for line in str(raw or "").splitlines() if line.strip()]
    if not lines:
        raise ValueError(
            "رفض — يومية الموقع: resources مطلوبة: سطر لكل عمالة/معدة بصيغة kind|name|count|hours_each|idle_hours ومفيش حاجة اتحفظت. resources is required: one line per labor/equipment line as "
            "kind|name|count|hours_each|idle_hours — refused, nothing stored"
        )
    resources = []
    for line in lines:
        parts = [part.strip() for part in line.split("|")]
        if len(parts) != 5:
            raise ValueError(
                f"رفض — يومية الموقع: سطر المورد {line!r} لازم يكون kind|name|count|hours_each|idle_hours ومفيش حاجة اتحفظت. resource line {line!r} must be kind|name|count|hours_each|idle_hours — refused, nothing stored"
            )
        resources.append(_resource(parts[0], parts[1], parts[2], parts[3], parts[4]))
    return resources


def _entry(fields: dict[str, Any]) -> tuple[str, Decimal, str, list[dict[str, Any]]]:
    weather = _required(fields, "weather")
    stopped = _hours(fields, "stopped_hours")
    work_done = _text(fields, "work_done")
    resources = _resources_from_text(str(fields.get("resources") or ""))
    return weather, stopped, work_done, resources


def _insert_resources(self: Store, entry_id: int, resources: list[dict[str, Any]]) -> None:
    for r in resources:
        self.conn.execute(
            "INSERT INTO site_diary_resources "
            "(entry_id, kind, name, count, hours_each, idle_hours) VALUES (?,?,?,?,?,?)",
            (entry_id, r["kind"], r["name"], r["count"], r["hours_each"], r["idle_hours"]),
        )


def _decorate(self: Store, row: dict[str, Any]) -> dict[str, Any]:
    resources = []
    for r in self.conn.execute("SELECT * FROM site_diary_resources WHERE entry_id=? ORDER BY kind, id", (row["id"],)):
        item = dict(r)
        gross = Decimal(item["count"]) * Decimal(item["hours_each"])
        # A cancelled day's derived hours read zero on screen and in
        # the export, so summing the column never counts it; the
        # entered count, hours and idle stay as recorded.
        standing = row["status"] != "cancelled"
        item["gross_hours"] = gross if standing else Decimal(0)
        item["productive_hours"] = gross - Decimal(item["idle_hours"]) if standing else Decimal(0)
        resources.append(item)
    row["resources"] = resources
    row["measurement_links"] = [
        dict(r)
        for r in self.conn.execute(
            "SELECT l.id AS link_id, s.id AS sheet_id, s.claim_id, s.item_id, "
            "s.location, s.quantity, s.measured_on, i.code AS item_code "
            "FROM site_diary_measurement_links l "
            "JOIN measurement_sheets s ON s.id=l.measurement_sheet_id "
            "JOIN items i ON i.id=s.item_id WHERE l.entry_id=? ORDER BY l.id",
            (row["id"],),
        )
    ]
    row["delay_links"] = [
        dict(r)
        for r in self.conn.execute(
            "SELECT l.id AS link_id, l.claim_event_id, l.ordered_delay_id, "
            "e.number AS event_number, d.reference AS delay_reference "
            "FROM site_diary_delay_links l "
            "LEFT JOIN claim_events e ON e.id=l.claim_event_id "
            "LEFT JOIN ordered_delays d ON d.id=l.ordered_delay_id "
            "WHERE l.entry_id=? ORDER BY l.id",
            (row["id"],),
        )
    ]
    return row


def _list_site_diary(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        _decorate(self, dict(r))
        for r in self.conn.execute(
            "SELECT * FROM site_diary_entries WHERE contract_id=? ORDER BY diary_date, id",
            (contract_id,),
        )
    ]


def _get_site_diary(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM site_diary_entries WHERE id=?", (entry_id,)).fetchone()
    return _decorate(self, dict(row)) if row else None


def _standing_entry(self: Store, entry_id: int) -> dict[str, Any]:
    row = _get_site_diary(self, entry_id)
    if not row:
        raise ValueError(
            "رفض — يومية الموقع: قيد اليومية مش موجود ومفيش حاجة اتغيرت. site diary entry not found — nothing changed"
        )
    if row["status"] != "standing":
        raise ValueError(
            f"رفض — يومية الموقع: يومية {row['diary_date']} حالتها {row['status']} ومفيش حاجة اتغيرت. diary {row['diary_date']} is {row['status']} — nothing changed"
        )
    return row


def _create_site_diary(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        diary_date = _date(fields)
        weather, stopped, work_done, resources = _entry(fields)
        for row in _list_site_diary(self, contract_id):
            if row["diary_date"] == diary_date:
                raise ValueError(
                    f"رفض — يومية الموقع: يومية {diary_date} مسجلة قبل كده (الحالة {row['status']})؛ قيد واحد في اليوم ونفس التاريخ مرتين مرفوض ومفيش حاجة اتحفظت. diary {diary_date} is already recorded (status {row['status']}); "
                    "one entry per day — same date twice refused, nothing stored"
                )
        cur = self.conn.execute(
            "INSERT INTO site_diary_entries "
            "(contract_id, diary_date, weather, stopped_hours, work_done, history) "
            "VALUES (?,?,?,?,?,?)",
            (contract_id, diary_date, weather, str(stopped), work_done, f"weather {weather}"),
        )
        entry_id = cur.lastrowid
        assert entry_id is not None
        _insert_resources(self, entry_id, resources)
        self.conn.commit()
        return entry_id


def _correct_site_diary(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_entry(self, entry_id)
        weather, stopped, work_done, resources = _entry(fields)

        def shape(items: list[dict[str, Any]]) -> list[tuple[str, str, int, Decimal, Decimal]]:
            return sorted(
                (r["kind"], r["name"], int(r["count"]), Decimal(r["hours_each"]), Decimal(r["idle_hours"]))
                for r in items
            )

        if (
            weather == row["weather"]
            and stopped == Decimal(row["stopped_hours"])
            and work_done == row["work_done"]
            and shape(resources) == shape(row["resources"])
        ):
            raise ValueError(
                f"رفض — يومية الموقع: يومية {row['diary_date']} واقفة بالضبط زي ما التصحيح ده بيقول — نفس التصحيح مرتين مرفوض ومفيش حاجة اتغيرت. diary {row['diary_date']} already stands exactly as this correction "
                "states — same correction twice refused, nothing changed"
            )
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected (was weather {row['weather']}): {reason}").strip()
        self.conn.execute(
            "UPDATE site_diary_entries SET weather=?, stopped_hours=?, work_done=?, history=? WHERE id=?",
            (weather, str(stopped), work_done, history, entry_id),
        )
        self.conn.execute("DELETE FROM site_diary_resources WHERE entry_id=?", (entry_id,))
        _insert_resources(self, entry_id, resources)
        self.conn.commit()


def _set_site_diary_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_site_diary(self, entry_id)
        if not row:
            raise ValueError(
                "رفض — يومية الموقع: قيد اليومية مش موجود ومفيش حاجة اتغيرت. site diary entry not found — nothing changed"
            )
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"رفض — يومية الموقع: يومية {row['diary_date']} حالتها {row['status']} ومش هتتنقل لـ{status} من هنا ومفيش حاجة اتغيرت. diary {row['diary_date']} is {row['status']}; it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        self.conn.execute("UPDATE site_diary_entries SET status=?, history=? WHERE id=?", (status, history, entry_id))
        self.conn.commit()


def _link_measurement(self: Store, entry_id: int, sheet_id: int) -> None:
    with self.immediate():
        row = _standing_entry(self, entry_id)
        sheet = self.conn.execute(
            "SELECT s.id, c.contract_id FROM measurement_sheets s JOIN claims c ON c.id=s.claim_id WHERE s.id=?",
            (sheet_id,),
        ).fetchone()
        if not sheet:
            raise ValueError(
                f"رفض — يومية الموقع: ورقة الحصر {sheet_id} مش موجودة ومفيش حاجة اتربطت. measurement sheet {sheet_id} not found — nothing linked"
            )
        if sheet["contract_id"] != row["contract_id"]:
            raise ValueError(
                f"رفض — يومية الموقع: ورقة الحصر {sheet_id} بتاعة عقد تاني ومفيش حاجة اتربطت. measurement sheet {sheet_id} belongs to another contract — nothing linked"
            )
        for link in row["measurement_links"]:
            if link["sheet_id"] == sheet_id:
                raise ValueError(
                    f"رفض — يومية الموقع: ورقة الحصر {sheet_id} مربوطة قبل كده بيومية {row['diary_date']} ومفيش حاجة هتتربط مرتين. measurement sheet {sheet_id} is already linked to diary "
                    f"{row['diary_date']} — nothing linked twice"
                )
        self.conn.execute(
            "INSERT INTO site_diary_measurement_links (entry_id, measurement_sheet_id) VALUES (?,?)",
            (entry_id, sheet_id),
        )
        self.conn.commit()


def _unlink_measurement(self: Store, entry_id: int, sheet_id: int, reason: str) -> None:
    with self.immediate():
        row = _standing_entry(self, entry_id)
        reason = _reason(reason)
        cur = self.conn.execute(
            "DELETE FROM site_diary_measurement_links WHERE entry_id=? AND measurement_sheet_id=?",
            (entry_id, sheet_id),
        )
        if cur.rowcount == 0:
            raise ValueError(
                f"رفض — يومية الموقع: ورقة الحصر {sheet_id} مش مربوطة بيومية {row['diary_date']}. measurement sheet {sheet_id} is not linked to diary {row['diary_date']}"
            )
        history = (row["history"] + f"\nunlinked measurement sheet {sheet_id}: {reason}").strip()
        self.conn.execute("UPDATE site_diary_entries SET history=? WHERE id=?", (history, entry_id))
        self.conn.commit()


def _link_delay(self: Store, entry_id: int, delay_kind: str, delay_id: int) -> None:
    with self.immediate():
        row = _standing_entry(self, entry_id)
        if delay_kind == "claim_event":
            found = self.conn.execute(
                "SELECT contract_id, number AS ref FROM claim_events WHERE id=?", (delay_id,)
            ).fetchone()
            column = "claim_event_id"
        elif delay_kind == "ordered_delay":
            found = self.conn.execute(
                "SELECT contract_id, reference AS ref FROM ordered_delays WHERE id=?", (delay_id,)
            ).fetchone()
            column = "ordered_delay_id"
        else:
            raise ValueError(
                f"رفض — يومية الموقع: delay_kind {delay_kind!r} مش معروف ولازم يختار صراحة claim_event أو ordered_delay ومفيش حاجة اتربطت. delay_kind {delay_kind!r} must be chosen explicitly as claim_event or ordered_delay — nothing linked"
            )
        if not found:
            raise ValueError(
                f"رفض — يومية الموقع: {delay_kind} {delay_id} مش موجود ومفيش حاجة اتربطت. {delay_kind} {delay_id} not found — nothing linked"
            )
        if found["contract_id"] != row["contract_id"]:
            raise ValueError(
                f"رفض — يومية الموقع: {delay_kind} {found['ref']} بتاع عقد تاني ومفيش حاجة اتربطت. {delay_kind} {found['ref']} belongs to another contract — nothing linked"
            )
        for link in row["delay_links"]:
            if link[column] == delay_id:
                raise ValueError(
                    f"رفض — يومية الموقع: {delay_kind} {found['ref']} مربوط قبل كده بيومية {row['diary_date']} ومفيش حاجة هتتربط مرتين. {delay_kind} {found['ref']} is already linked to diary {row['diary_date']} — nothing linked twice"
                )
        self.conn.execute(
            f"INSERT INTO site_diary_delay_links (entry_id, {column}) VALUES (?,?)",
            (entry_id, delay_id),
        )
        self.conn.commit()


def _unlink_delay(self: Store, entry_id: int, delay_kind: str, delay_id: int, reason: str) -> None:
    with self.immediate():
        row = _standing_entry(self, entry_id)
        reason = _reason(reason)
        column = {"claim_event": "claim_event_id", "ordered_delay": "ordered_delay_id"}.get(delay_kind)
        if column is None:
            raise ValueError(
                f"رفض — يومية الموقع: delay_kind {delay_kind!r} مش claim_event ولا ordered_delay. delay_kind {delay_kind!r} is not claim_event or ordered_delay"
            )
        cur = self.conn.execute(
            f"DELETE FROM site_diary_delay_links WHERE entry_id=? AND {column}=?",
            (entry_id, delay_id),
        )
        if cur.rowcount == 0:
            raise ValueError(
                f"رفض — يومية الموقع: {delay_kind} {delay_id} مش مربوط بيومية {row['diary_date']}. {delay_kind} {delay_id} is not linked to diary {row['diary_date']}"
            )
        history = (row["history"] + f"\nunlinked {delay_kind} {delay_id}: {reason}").strip()
        self.conn.execute("UPDATE site_diary_entries SET history=? WHERE id=?", (history, entry_id))
        self.conn.commit()


def _site_diary_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_site_diary(self, contract_id) if r["status"] == "standing"]
    totals: dict[str, Any] = {"days": len(rows), "stopped_hours": Decimal(0)}
    for kind in _KINDS:
        totals[f"{kind}_gross"] = Decimal(0)
        totals[f"{kind}_productive"] = Decimal(0)
        totals[f"{kind}_idle"] = Decimal(0)
    for row in rows:
        totals["stopped_hours"] += Decimal(row["stopped_hours"])
        for r in row["resources"]:
            totals[f"{r['kind']}_gross"] += r["gross_hours"]
            totals[f"{r['kind']}_productive"] += r["productive_hours"]
            totals[f"{r['kind']}_idle"] += Decimal(r["idle_hours"])
    return totals
