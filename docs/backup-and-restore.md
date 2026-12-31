# Backup and restore

If the database file itself is corrupt or not a Claimward
database, the program refuses to start with a named message and
exit code 1, changing nothing: set the file aside, restore a
backup copy, and try again.

## Record rules

From the main screen: **Backup** downloads a copy of the whole database
with a name containing its date, time and fractional seconds
(`claimward-backup-YYYYMMDD-HHMMSS-ffffff.sqlite3`), so two successive
copies do not overwrite each other, and **Restore** uploads a copy,
checks `integrity_check` and that no row points to a record that does
not exist (`foreign_key_check`), and the rollback warning counts the
records of the five kinds (materials/diary/register/cost/purchase) in
the copy and in the current database so you can verify before
confirming; it warns and refuses if the copy is older than current
approved work (silent rollback is forbidden) except with explicit
confirmation, every restore refusal names the file you chose, and a
corrupt or truncated copy is refused by name with nothing restored and
the current database intact. Manually: stop the program and copy the
database file; manual restore is copying the file over it while stopped,
then starting and reconciling the totals.
