"""Database schema and stepwise migrations.

Decimals are stored as TEXT so no binary floating point ever touches
money or quantities.  ``PRAGMA user_version`` records how far a
database file has been migrated; each step is idempotent (a column
is added only when missing), so a file created before versioning,
or part-way through a step, upgrades cleanly and re-opening an
up-to-date file changes nothing.
"""

from .store_migrations import MIGRATIONS, SCHEMA_VERSION, apply_migrations
from .store_schema_tables import SCHEMA

__all__ = ["MIGRATIONS", "SCHEMA", "SCHEMA_VERSION", "apply_migrations"]
