"""A refused entry hands the typed values back for correction.

The error page alone dropped everything the engineer had typed, so
a long diary, cost or purchase entry had to be retyped from memory
after one wrong field.  The retry form posts to the same screen
with every submitted value in place (escaped); the CSRF field is
injected by the usual pass, and an uploaded file is never echoed —
the user chooses it again, named on the form.  Opaque tokens (the
CSRF field, an import preview id) are not typed values: when they
are all a refused send carried — resending an import confirmation
that already applied — there is nothing to fix by editing, so no
send-again form is offered and the refusal stands alone.  A form
left open across a restart carries the old run's CSRF token: that
same-site refusal (the foreign Origin/Host checks already passed)
hands the typed values back too, with the fresh token injected by
the usual pass, instead of dropping the whole entry.  A field
sent more than once with different values is refused by name;
the entry still comes back, with the conflicting values as a
choice none of which is preselected, because picking one
silently is what that refusal exists to avoid.
"""

from __future__ import annotations

import html
from typing import Any

from ..money import ROUNDING_RULES

Response = tuple[int, str, bytes, dict[str, str]]

# The subcontractor form comes back after a refusal with the field
# names and lists it had, not raw field names and text boxes: the
# labels and options below are the subcontractor form's own.
_FIELD_LABELS = {
    "code": "Subcontract code",
    "name_ar": "Name Arabic",
    "name_en": "Name English",
    "scope_ar": "Scope Arabic",
    "scope_en": "Scope English",
    "currency": "Currency",
    "due_days": "Due days",
    "retention_pct": "Retention %",
    "retention_release": "Retention release",
    "advance_amount": "Advance amount (0.00 = none)",
    "advance_recovery_pct": "Advance recovery %",
    "interest_basis": "Interest basis / not agreed",
    "delay_damages": "Delay damages / none",
    "tax_withholding": "Tax withholding / none",
    "tax_pct": "Tax % of certified (0 = none)",
    "delay_damages_amount": "Delay damages per claim (0 = none)",
    "stated_price": "Stated price",
    "completion_date": "Completion date",
    "defects_end_date": "Defects end date",
    "due_rule": "Due rule",
    "rounding_rule": "Rounding",
    "negative_net_rule": "Negative net",
    "overpayment_rule": "Overpayment rule",
}
_FIELD_OPTIONS: dict[str, list[tuple[str, str]]] = {
    "due_rule": [
        ("after_certification", "days after sub-claim certification"),
        ("after_main_receipt", "days after main payment received"),
    ],
    "rounding_rule": list(ROUNDING_RULES.items()),
    "negative_net_rule": [
        ("carry_forward_excess", "carry forward excess"),
        ("negative_payable", "negative payable"),
        ("refuse_certification", "refuse certification"),
    ],
    "overpayment_rule": [
        ("", "— not chosen —"),
        ("offset_next_claim", "offset next claim"),
        ("recoverable_due", "recoverable due"),
        ("refuse_below_paid", "refuse below paid"),
    ],
}


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def with_retry_form(
    response: Response,
    path: str,
    form: dict[str, Any],
    files: dict[str, tuple[str, bytes]],
    statuses: tuple[int, ...] = (400,),
) -> Response:
    status, content_type, payload, headers = response
    if status not in statuses or "text/html" not in content_type:
        return response
    fields: list[str] = []
    for name, raw in form.items():
        if name in ("csrf_token", "preview_id"):
            continue
        values = raw if isinstance(raw, list) else [raw]
        distinct: list[str] = []
        for value in values:
            if str(value) not in distinct:
                distinct.append(str(value))
        if len(distinct) > 1:
            choices = "".join(
                f"<label><input type='radio' name='{_esc(name)}' value='{_esc(text)}' required> {_esc(text)}</label>"
                for text in distinct
            )
            fields.append(f"<div><label>{_esc(_FIELD_LABELS.get(name, name))}</label>{choices}</div>")
            continue
        for text in distinct:
            options = _FIELD_OPTIONS.get(name)
            if options is not None:
                rendered = "".join(
                    f"<option value='{_esc(value)}'{' selected' if value == text else ''}>{_esc(label)}</option>"
                    for value, label in options
                )
                if text and text not in {value for value, _label in options}:
                    rendered += f"<option value='{_esc(text)}' selected>{_esc(text)}</option>"
                control = f"<select name='{_esc(name)}'><option value=''>— choose —</option>{rendered}</select>"
            elif "\n" in text:
                control = f"<textarea name='{_esc(name)}' rows='4'>{_esc(text)}</textarea>"
            else:
                control = f"<input name='{_esc(name)}' value='{_esc(text)}'>"
            fields.append(f"<div><label>{_esc(_FIELD_LABELS.get(name, name))}</label>{control}</div>")
    if not fields and not files:
        return response
    file_note = ""
    if files:
        names = ", ".join(files[name][0] for name in sorted(files))
        file_note = f"<p>choose the file again: {_esc(names)}</p>" + "".join(
            f"<div><label>{_esc(name)} ({_esc(files[name][0])})</label><input type='file' name='{_esc(name)}'></div>"
            for name in sorted(files)
        )
    retry = (
        "<h2>Your entry is kept</h2>"
        "<p>fix the named field and send again without retyping.</p>"
        f"<form method='post' action='{_esc(path)}' "
        "enctype='multipart/form-data'>"
        + "".join(fields)
        + file_note
        + "<button type='submit'>Send again</button></form>"
    )
    text = payload.decode("utf-8")
    if "</main>" in text:
        text = text.replace("</main>", retry + "</main>", 1)
    else:
        text += retry
    return status, content_type, text.encode("utf-8"), headers
