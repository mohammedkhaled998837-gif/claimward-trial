"""Form body parsing: strict UTF-8, multipart fields and files."""

from __future__ import annotations

import re
from urllib.parse import parse_qs


def parse_multipart(content_type: str | None, body: bytes) -> tuple[dict[str, list[str]], dict[str, tuple[str, bytes]]]:
    """Minimal multipart/form-data parser (fields + files)."""
    match = re.search(r"boundary=([^;]+)", content_type or "")
    if not match:
        return {}, {}
    boundary = match.group(1).strip().strip('"').encode()
    form: dict[str, list[str]] = {}
    files: dict[str, tuple[str, bytes]] = {}
    for part in body.split(b"--" + boundary):
        if part in (b"", b"--", b"--\r\n", b"\r\n"):
            continue
        part = part.removeprefix(b"\r\n").removesuffix(b"\r\n")
        if part.endswith(b"--"):
            part = part[:-2].removesuffix(b"\r\n")
        header_blob, _, content = part.partition(b"\r\n\r\n")
        headers = header_blob.decode("utf-8")  # strict: no character lost
        name_match = re.search(r'name="([^"]+)"', headers)
        if not name_match:
            continue
        name = name_match.group(1)
        filename_match = re.search(r'filename="([^"]*)"', headers)
        if filename_match is not None:
            # A Windows browser can send the full path
            # (C:\Users\...\file.csv); keep only the file name
            # so refusals and the import record never carry the
            # user's folders. A path ending in a separator names
            # no file, like an empty filename.
            bare = re.split(r"[\\/]", filename_match.group(1))[-1]
            if bare:
                upload = (bare, content)
                if name in form:
                    raise ValueError(
                        f"الخانة {name} وصلت كقيمة وكملف في نفس "
                        f"الطلب — field {name} was sent as both a "
                        f"value and a file; send it once; "
                        f"nothing was saved"
                    )
                if name in files and files[name] != upload:
                    raise ValueError(
                        f"خانة الملف {name} وصلت أكتر من مرة بملفات "
                        f"مختلفة ({files[name][0]}, {upload[0]}) — "
                        f"file field {name} was sent more than once "
                        f"with different files; send it once; "
                        f"nothing was saved"
                    )
                files[name] = upload
        else:
            if name in files:
                raise ValueError(
                    f"الخانة {name} وصلت كملف وكقيمة في نفس الطلب — "
                    f"field {name} was sent as both a file and a "
                    f"value; send it once; nothing was saved"
                )
            form.setdefault(name, []).append(content.decode("utf-8"))
    return form, files


def parse_body(content_type: str | None, body: bytes) -> tuple[dict[str, list[str]], dict[str, tuple[str, bytes]]]:
    """Strict UTF-8: undecodable form text is rejected, never replaced."""
    try:
        if content_type and content_type.startswith("multipart/form-data"):
            return parse_multipart(content_type, body)
        form = parse_qs(body.decode("utf-8"), keep_blank_values=True)
        return form, {}
    except UnicodeDecodeError as exc:
        raise ValueError(
            "form text is not valid UTF-8 — nothing was saved; retype it and retry (النص مش UTF-8 سليم، ما اتحفظش حاجة)"
        ) from exc
