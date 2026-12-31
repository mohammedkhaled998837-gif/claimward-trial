# Import safety

- **Encoding is your explicit choice**: explicit encoding choice,
  strict decoding, no character lost.
- **The same file twice is refused**: duplicate file/document
  rejected; totals unchanged. Item-code and payment-reference
  identity ignores case, space spelling and invisible format
  characters.
- **An empty cell is an error by line number**: an empty required
  cell is never filled with a value from the program — in files
  and in forms alike.
- **Form protection**: CSRF token in every POST form and in no GET
  form, so it never shows in the page address or browser history
  after a search; foreign Origin/Host POSTs and foreign-Host GETs
  rejected whatever the header-name case, and a malformed Host
  that merely starts with a loopback name is foreign, not local;
  a Host sent twice in one request is a named 400 even when both
  values are local, a request with no Host, an empty Host, or an
  impossible port is a named 400, an authority inside the request
  target itself that differs from the Host is a named 400, and an
  Origin or Referer repeated with different values is refused
  naming them; a malformed Content-Length is a named 400, never a
  dropped connection, a declared request body over 20 MB
  (20971520 bytes) is a named 413 before any byte is read, a body
  that arrives incomplete is refused by name (400) with nothing
  saved, and a client disconnect mid-request is noted in one
  quiet line on the server instead of an error traceback.
- **A file that is all errors says "0 imported"**: an all-invalid
  file reports 0 imported, and never reports success when it
  imported nothing.
- **The delimiter is detected and shown**: semicolon CSV imports
  with the delimiter shown.
- **A measurement-sheet date must fall inside the claim period**:
  an outside date is refused naming the date and the period,
  nothing is saved — on import every offending row is named at
  once and 0 is imported.
- **A measurement sheet itself is sanity-checked**: positive
  quantity, a whole written count up to 1000000, 300-character
  short fields, at least one evidence field on a screen sheet,
  and numeric dimensions equal to the quantity alone or x count
  unless explicitly confirmed; the same checks name imported
  rows. The sheets attached to a claim for an item must total
  that item's current quantity in the claim, or submitting and
  certifying refuse by name -- item, sheet total, claimed current
  quantity -- until the difference is confirmed explicitly with
  confirm_sheet_mismatch; an item with no sheets is untouched,
  evidence stays optional.
- **Encoding is your explicit choice**: UTF-8 or Windows-1256 (the
  Arabic CSV Excel on Windows produces), and decoding is strict — a
  file that is not valid in the chosen encoding is refused with a
  clear message, and no character is lost or silently replaced.
  Arabic entered as data still works; program text and refusals are
  in English.
- **The same file twice is refused**: the file content fingerprint
  (SHA-256) is stored and unique in the database for each contract
  and file type; a repeat is refused and the totals do not change,
  so the client is never charged twice. A variation order number
  and a claim number likewise never repeat. Item-code and
  payment-reference identity ignores letter case, space spelling,
  and invisible format characters: `A1`, `a1`, and `A` followed by a
  zero-width space then `1` are one item, not two, and a payment
  reference in a different visible spelling is the same payment and
  is refused naming the recorded reference.
- **An empty cell is an error by line number**, never filled with a
  value from the program — in files and in forms alike.
- **Form protection**: every POST form carries a CSRF token the
  server verifies, and a GET form never carries one, so it never
  appears in the page address or the browser history after a search.
  POST requests from a foreign Origin or Host are refused, and a
  GET with a foreign Host is refused whatever the header-name case
  (`Host`, `HOST`, and `host` are one header); a malformed Host that
  merely begins with a local name is not local; a Host repeated in
  one request is refused with a 400 naming both values even if both
  are local; a request with no Host, an empty Host, or an impossible
  port is refused with a named 400; an authority inside the request
  target itself that differs from the Host is refused with a named
  400; an Origin or Referer repeated with different values is
  refused naming the values; an invalid `Content-Length` is refused
  with a 400 naming the value instead of dropping the connection; a
  declared request body over 20 megabytes (20971520 bytes) is
  refused with a 413 naming the limit before any byte is read; a
  body that arrives short of its declared length is refused with a
  400 naming the shortfall and nothing from it is saved; and a
  client disconnecting mid-request is logged as one quiet line on
  the server instead of a traceback.
- **A file that is all errors says "0 imported"** explicitly, and
  never reports success when it imported nothing.
- **The delimiter is detected and shown**: comma or semicolon; a
  semicolon file imports correctly with the delimiter shown in the
  preview.
- Numbers in files are explicit ASCII decimals; Arabic-Indic
  digits, thousands separators, and text such as `TBD` are reported
  as errors by line number and never guessed. Dates take only two
  forms: `YYYY-MM-DD` and `DD/MM/YYYY`. A measurement-sheet date
  must fall inside the claim period: an outside date is refused
  naming the date and the period, with nothing saved (on import,
  every offending line at once and 0 imported), and the date or the
  claim period is corrected from the screen.
- A measurement sheet itself is sanity-checked: the quantity must
  be positive (a negative correction goes to the claim quantities
  with a written reason, GCC 44.6), a written count must be a
  positive whole number up to 1000000, location, dimensions, and
  measurer are limited to 300 characters, a screen sheet must carry
  at least one evidence field (location, dimensions, count,
  measurement date, or measurer) or the quantity alone is not a
  sheet, and numeric dimensions such as 2x3x4 must equal the
  quantity alone or times the count, or the refusal names both
  numbers — an explicit `confirm_sanity` confirmation passes a
  difference with a real cause, such as a unit conversion. The same
  checks apply to measurement-file lines by line number. The sheets
  for an item in a claim must total that item's current quantity in
  the claim, or submitting and certifying are refused naming the
  item, the sheet total, and the current quantity, until the user
  confirms the difference explicitly (`confirm_sheet_mismatch`) —
  only part measured, or more measured than claimed. An item with
  no sheets is left as it is: evidence is optional.
