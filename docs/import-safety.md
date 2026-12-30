# Import safety

  (Explicit encoding choice, strict decoding, no character lost.)
  (Duplicate file/document rejected; totals unchanged. Item-code
  and payment-reference identity ignores case, space spelling and
  invisible format characters.)
(Empty required cell = row-numbered error.)
  (CSRF token in every POST form and in no GET form, so it never
  shows in the page address or browser history after a search; foreign
  Origin/Host POSTs and foreign-Host GETs rejected whatever the
  header-name case, and a malformed Host that merely starts with
  a loopback name is foreign, not local; a Host sent twice in
  one request is a named 400 even when both values are local,
  a request with no Host, an empty Host, or an impossible port
  is a named 400, an authority inside the request target itself
  that differs from the Host is a named 400, and an Origin or Referer repeated with different values is
  refused naming them; a malformed
  Content-Length is a named 400,
  never a dropped connection, a declared request body over
  20 MB (20971520 bytes) is a named 413 before any byte is read,
  a body that arrives incomplete is refused by name (400) with
  nothing saved, and a client disconnect mid-request is noted in
  one quiet line on the server instead of an error traceback.)
(All-invalid file reports 0 imported.)
  (Semicolon CSV imports with the delimiter shown.)
(A measurement-sheet date must fall inside
  the claim period; an outside date is refused naming the date and
  the period, nothing is saved — on import every offending row is
  named at once and 0 is imported.)
  (A measurement sheet is sanity-checked: positive quantity, a
  whole written count up to 1000000, 300-character short fields, at
  least one evidence field on a screen sheet, and numeric
  dimensions equal to the quantity alone or x count unless explicitly
  confirmed; the same checks name imported rows. The sheets attached
  to a claim for an item must total that item's current quantity in
  the claim, or submitting and certifying refuse by name -- item,
  sheet total, claimed current quantity -- until the difference is
  confirmed explicitly with confirm_sheet_mismatch; an item with no
  sheets is untouched, evidence stays optional.)
