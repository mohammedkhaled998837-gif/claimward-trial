"""Backup download and restore handlers."""

from __future__ import annotations

import sqlite3
from datetime import datetime

from .common import Files, Form, PageHost, Response, _first, error_page, redirect


class BackupMixin(PageHost):
    def backup_download(self) -> Response:
        # Serialize through a temp file in workspace tmp via backup API.
        import os
        import sqlite3 as _sqlite3
        import tempfile

        fd, path = tempfile.mkstemp(dir=os.environ.get("TMPDIR") or None, suffix=".sqlite3")
        os.close(fd)
        dest: sqlite3.Connection | None = None
        try:
            dest = _sqlite3.connect(path)
            self.store.conn.backup(dest)
            dest.close()
            dest = None
            with open(path, "rb") as handle:
                payload = handle.read()
        finally:
            # Close before unlink: Windows cannot delete an open file.
            if dest is not None:
                dest.close()
            os.unlink(path)
        return (
            200,
            "application/octet-stream",
            payload,
            {"Content-Disposition": f"attachment; filename=claimward-backup-{datetime.now():%Y%m%d-%H%M%S-%f}.sqlite3"},
        )

    def restore_backup(self, form: Form, files: Files) -> Response:
        import os
        import sqlite3 as _sqlite3
        import tempfile

        filename, data = files.get("backup_file", ("", b""))
        if not filename or not data.startswith(b"SQLite format 3"):
            return error_page(
                [f"الملف {filename} مش قاعدة SQLite صالحة — {filename} is not a valid backup; nothing restored"],
                "/",
            )
        fd, path = tempfile.mkstemp(dir=os.environ.get("TMPDIR") or None, suffix=".sqlite3")
        probe: sqlite3.Connection | None = None
        source: sqlite3.Connection | None = None
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
            probe = _sqlite3.connect(path)
            integrity = probe.execute("PRAGMA integrity_check").fetchone()[0]
            if integrity != "ok":
                probe.close()
                return error_page(
                    [
                        f"النسخة {filename} تالفة: فحص السلامة قال {integrity}؛ مفيش حاجة اتاسترجعت — "
                        f"backup {filename} integrity_check: {integrity}; nothing restored"
                    ],
                    "/",
                )
            # A row pointing at a parent that does not exist (the file
            # was copied/edited with foreign_keys off) passes integrity
            # and schema, then vanishes from every total after restore.
            orphans = probe.execute("PRAGMA foreign_key_check").fetchall()
            if orphans:
                probe.close()
                tables = ", ".join(sorted({str(row[0]) for row in orphans}))
                return error_page(
                    [
                        f"النسخة {filename} فيها {len(orphans)} سجل يتيم في {tables} "
                        "بيشاور على سجلات مش موجودة؛ مفيش حاجة اتاسترجعت — "
                        f"backup {filename} has {len(orphans)} orphan row(s) in {tables} "
                        "pointing at records that do not exist; nothing restored"
                    ],
                    "/",
                )

            # Full schema validation: backup must carry every table
            # and column the current database has. Confirm authorizes
            # rollback, never a non-Claimward schema.
            def schema_of(conn: sqlite3.Connection) -> dict[str, set[str]]:
                result: dict[str, set[str]] = {}
                for (name,) in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                ):
                    result[name] = {r[1] for r in conn.execute(f"PRAGMA table_info({name})")}
                return result

            backup_schema = schema_of(probe)
            current_schema = schema_of(self.store.conn)
            # A backup from before withholding lines / advance
            # instalments existed has no such table; it is still a Claimward database,
            # and the table is created empty after the restore.
            schema_ok = all(
                table in backup_schema and cols.issubset(backup_schema[table])
                for table, cols in current_schema.items()
                if table not in ("withholdings", "advance_instalments")
            )
            if not schema_ok:
                probe.close()
                return error_page(
                    [
                        f"الملف {filename} مش قاعدة بيانات Claimward (البنية مش مطابقة)؛ "
                        "مفيش حاجة اتاسترجعت — "
                        f"backup {filename} is not a Claimward database (schema does not match); nothing restored"
                    ],
                    "/",
                )

            def fingerprint(conn: sqlite3.Connection) -> tuple[int, ...]:
                counts = []
                for sql in (
                    "SELECT COUNT(*) FROM contracts",
                    "SELECT COUNT(*) FROM claims WHERE status='certified'",
                    "SELECT COALESCE(MAX(number),0) FROM claims WHERE status='certified'",
                    "SELECT COUNT(*) FROM deductions",
                    "SELECT COUNT(*) FROM audit_trail",
                ):
                    try:
                        counts.append(conn.execute(sql).fetchone()[0])
                    except _sqlite3.Error:
                        counts.append(0)
                for table in (
                    "materials_on_site",
                    "site_diary_entries",
                    "temporary_works",
                    "cost_positions",
                    "purchase_orders",
                    "subcontracts",
                    "sub_claims",
                    "sub_payments",
                    "sub_deductions",
                    "withholdings",
                    "advance_instalments",
                ):
                    try:
                        counts.append(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
                    except _sqlite3.Error:
                        counts.append(0)
                try:
                    counts.append(
                        conn.execute("SELECT COUNT(*) FROM sub_claims WHERE status='certified'").fetchone()[0]
                    )
                except _sqlite3.Error:
                    counts.append(0)
                return tuple(counts)

            backup_totals = fingerprint(probe)
            current_totals = fingerprint(self.store.conn)

            def content_hash(conn: sqlite3.Connection) -> str:
                import hashlib

                digest = hashlib.sha256()
                names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
                for name in names:
                    digest.update(name.encode())
                    try:
                        rows = conn.execute(f"SELECT * FROM {name}").fetchall()
                    except _sqlite3.Error:
                        continue
                    for row in sorted(rows, key=lambda r: repr(tuple(r))):
                        digest.update(repr(tuple(row)).encode())
                return digest.hexdigest()

            backup_hash = content_hash(probe)
            current_hash = content_hash(self.store.conn)
            probe.close()
            if backup_hash != current_hash and _first(form, "confirm_rollback") != "1":
                # Every count named in Arabic and English beside its
                # backup/current pair, never a bare tuple of numbers.
                labels = (
                    "عقود contracts",
                    "مستخلصات معتمدة certified claims",
                    "أعلى رقم مستخلص max claim number",
                    "خصومات deductions",
                    "سجل تدقيق audit trail",
                    "مواد بالموقع materials on site",
                    "يومية موقع site diary",
                    "أعمال مؤقتة temporary works",
                    "مواقف تكلفة cost positions",
                    "أوامر شراء purchase orders",
                    "عقود باطن subcontracts",
                    "مستخلصات باطن sub-claims",
                    "دفعات باطن sub-payments",
                    "خصومات باطن sub-deductions",
                    "مبالغ محجوزة withholdings",
                    "أقساط دفعة مقدمة advance instalments",
                    "مستخلصات باطن معتمدة certified sub-claims",
                )
                counts = "؛ ".join(
                    f"{label}: النسخة backup {backup} / الحالية current {current}"
                    for label, backup, current in zip(labels, backup_totals, current_totals, strict=True)
                )
                return error_page(
                    [
                        f"تحذير: النسخة {filename} أقدم من الشغل الحالي، والاسترجاع هيرجّع شغل معتمد. "
                        f"الأعداد — {counts}. أكّد صراحة بـ confirm_rollback=1 لو قصدك. "
                        "مفيش حاجة اتاسترجعت — "
                        f"stale backup rollback warning for {filename}: {counts}. "
                        "Restoring would roll back certified work; confirm "
                        "explicitly with confirm_rollback=1. Nothing restored."
                    ],
                    "/",
                )
            # Replace live DB content via backup API into current conn.
            source = _sqlite3.connect(path)
            source.backup(self.store.conn)
            source.close()
            # An older backup may lack newer tables;
            # create them empty and migrate, exactly as opening the
            # file directly would.
            from ..store_schema import SCHEMA, apply_migrations

            self.store.conn.executescript(SCHEMA)
            apply_migrations(self.store.conn)
            self.store.conn.commit()
        except (_sqlite3.Error, TypeError) as exc:
            # A truncated/corrupt backup must be a named refusal, never
            # a dropped connection; current DB untouched
            # because validation happens before any restore write.
            return error_page(
                [
                    f"backup file {filename} is damaged or truncated ({exc}); "
                    "nothing restored — ملف النسخة تالف أو مقطوع، "
                    "ومفيش حاجة اتاسترجعت"
                ],
                "/",
            )
        finally:
            # Close every connection on the temp file before unlink,
            # including when integrity_check throws on a truncated
            # backup: Windows cannot delete an open file, and the
            # failed unlink would mask the named refusal with a 500
            # and leave the temp file behind. Closing an already
            # closed connection is a no-op.
            for conn in (probe, source):
                if conn is not None:
                    conn.close()
            if os.path.exists(path):
                os.unlink(path)
        return redirect("/?restored=1")
