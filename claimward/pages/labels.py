"""Field-label and table-header association for screen-reader use.

Every rendered page passes through label_controls so each visible
form control carries an accessible name: a written label paired by
for/id, a wrapping label, a preceding label paired here, or an
aria-label taken from the control's placeholder or name.
"""

from __future__ import annotations

import html
import re

_TAG = re.compile(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)\b([^>]*)>")
_ATTR = re.compile(r"([a-zA-Z-]+)\s*=\s*(?:'([^']*)'|\"([^\"]*)\")")


def _attrs(raw: str) -> dict[str, str]:
    return {m.group(1).lower(): m.group(2) if m.group(2) is not None else m.group(3) for m in _ATTR.finditer(raw)}


def _with_attr(tag: str, name: str, value: str) -> str:
    suffix = "/>" if tag.endswith("/>") else ">"
    return tag[: -len(suffix)] + f" {name}='{html.escape(value, quote=True)}'" + suffix


def label_controls(body: str) -> str:
    """Associate every visible control with its label for keyboard use.

    Pages write ``<label>name</label><input name=...>``; without a
    for/id pair a screen reader announces no field name when tabbing.
    The label directly before a control gets ``for`` pointing at the
    control's (new, unique) id. A control with no label before it
    gets an aria-label from its placeholder, else from its name.
    Wrapped labels and existing for/id pairs are left alone.
    """
    used_ids = set(re.findall(r"\bid\s*=\s*'([^']*)'", body)) | set(re.findall(r'\bid\s*=\s*"([^"]*)"', body))
    # Ids a written <label for=...> already names, wherever the label
    # sits in the document: those controls keep that name untouched.
    label_fors = {
        m.group(1) if m.group(1) is not None else m.group(2)
        for m in re.finditer(r"<label\b[^>]*?\bfor\s*=\s*(?:'([^']*)'|\"([^\"]*)\")", body, re.IGNORECASE)
    }
    parts: list[str] = []
    pending_label: int | None = None
    label_stack: list[tuple[int, bool, bool]] = []  # part index, has for, wrapped a control
    counter = 0
    pos = 0
    for match in _TAG.finditer(body):
        text = body[pos : match.start()]
        if pending_label is not None and text.strip():
            pending_label = None
        parts.append(text)
        closing, tag, raw = match.group(1), match.group(2).lower(), match.group(3)
        whole = match.group(0)
        if tag == "label" and not closing:
            label_stack.append((len(parts), "for" in _attrs(raw), False))
            parts.append(whole)
        elif tag == "label" and closing:
            parts.append(whole)
            if label_stack:
                index, has_for, wrapped = label_stack.pop()
                if not has_for and not wrapped:
                    pending_label = index
        elif tag in ("input", "select", "textarea") and not closing:
            attr = _attrs(raw)
            if (attr.get("type") or "").lower() == "hidden":
                parts.append(whole)
            elif label_stack:
                index, has_for, _ = label_stack[-1]
                label_stack[-1] = (index, has_for, True)
                parts.append(whole)
            elif (attr.get("id") or "") in label_fors:
                pending_label = None
                parts.append(whole)
            elif pending_label is not None:
                control_id = attr.get("id") or ""
                if not control_id:
                    counter += 1
                    while f"field-{counter}" in used_ids:
                        counter += 1
                    control_id = f"field-{counter}"
                    used_ids.add(control_id)
                    whole = _with_attr(whole, "id", control_id)
                parts[pending_label] = _with_attr(parts[pending_label], "for", control_id)
                pending_label = None
                parts.append(whole)
            elif not (attr.get("aria-label") or "").strip():
                name = attr.get("placeholder") or (attr.get("name") or tag).replace("_", " ")
                parts.append(_with_attr(whole, "aria-label", name))
            else:
                parts.append(whole)
        else:
            if pending_label is not None and (not closing or tag in ("form", "div")):
                # A new element (or the label's container closing) between
                # label and control means they were not a pair after all,
                # except the </div> that wraps a labelled field pair.
                if tag not in ("br", "small"):
                    pending_label = None
            parts.append(whole)
        pos = match.end()
    parts.append(body[pos:])
    return "".join(parts)


_HEADER_ROW = re.compile(r"<table>\s*<tr>((?:<th(?:\s[^>]*)?>[^<]*</th>\s*)+)</tr>")
_HEADER_CELL = re.compile(r"<th(\s[^>]*)?>")
_ROW_HEADER = re.compile(r"(<tr>\s*)<th(\s[^>]*)?>")
_ROW = re.compile(r"<tr>(.*?)</tr>", re.S)
_BARE_CELL = re.compile(r"<th(\s[^>]*)?>(.*?)</th>", re.S)
_CLASS = re.compile(r"class=(['\"])(.*?)\1")


def _scoped(attrs: str | None, scope: str) -> str:
    if attrs and "scope=" in attrs:
        return f"<th{attrs}>"
    return f"<th scope='{scope}'{attrs or ''}>"


def table_headers(body: str) -> str:
    """Wrap an all-header first row in <thead> so browsers repeat the
    column labels on every printed page of a long table, and name
    each header cell's scope: column headers scope='col', a header
    cell opening a row beside value cells scope='row', so a screen
    reader announces a figure with its column or row. A first row
    pairing a label with a value cell is not a column header and is
    not wrapped; user-entered text is escaped before it reaches
    here, so markup-looking data is never converted."""

    def wrap(match: re.Match[str]) -> str:
        cells = _HEADER_CELL.sub(lambda cell: _scoped(cell.group(1), "col"), match.group(1))
        return f"<table><thead><tr>{cells}</tr></thead>"

    body = _HEADER_ROW.sub(wrap, body)
    body = _ROW_HEADER.sub(lambda row: row.group(1) + _scoped(row.group(2), "row"), body)
    return _ROW.sub(_total_cells, body)


def _total_cells(row: re.Match[str]) -> str:
    """A header cell left bare after scoping is a total value, not a
    header for any column or row: serve it as a data cell keeping
    its emphasis, so no figure is announced as a header."""
    cells = row.group(1)
    if cells.lstrip().startswith("<th scope='col'"):
        return row.group(0)

    def convert(cell: re.Match[str]) -> str:
        attrs = cell.group(1) or ""
        if "scope=" in attrs:
            return cell.group(0)
        if _CLASS.search(attrs):
            attrs = _CLASS.sub(lambda m: f"class={m.group(1)}{m.group(2)} total{m.group(1)}", attrs, count=1)
        else:
            attrs = f" class='total'{attrs}"
        return f"<td{attrs}>{cell.group(2)}</td>"

    return f"<tr>{_BARE_CELL.sub(convert, cells)}</tr>"
