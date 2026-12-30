#!/usr/bin/env python3
"""Generate the BOQ .xlsx fixtures from their .csv twins.

Standard library only (zipfile + XML strings), so the fixtures can be
regenerated anywhere Python runs, with no installed packages:

    python3 fixtures/make_xlsx.py

Reads boq-clean.csv and boq-dirty.csv next to this script and writes
boq-clean.xlsx and boq-dirty.xlsx with the same rows and values.
Text cells use inline strings (Arabic included); quantity/rate cells
that are plain ASCII decimals become numeric cells, exactly as a real
Excel BOQ would store them. The item_code column stays text so codes
like 01.01 keep their leading zero.
"""

import csv
import re
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
# ASCII digits only: \d also matches Arabic-Indic digits (١٠٠), which
# must stay text cells so the importer reports them instead of Excel
# silently storing the number 100.
NUMBER = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>
"""

RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>
"""

WORKBOOK = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="BOQ" sheetId="1" r:id="rId1"/></sheets></workbook>
"""

WORKBOOK_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>
"""

STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs></styleSheet>
"""


def column_letter(index):
    """1 -> A, 2 -> B, ... 27 -> AA."""
    letters = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters


def sheet_xml(rows):
    width = max(len(row) for row in rows)
    parts = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
        f'<dimension ref="A1:{column_letter(width)}{len(rows)}"/>',
        '<sheetViews><sheetView workbookViewId="0">'
        '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
        "</sheetView></sheetViews>",
        "<cols>"
        '<col min="1" max="1" width="12" customWidth="1"/>'
        '<col min="2" max="2" width="42" customWidth="1"/>'
        '<col min="3" max="3" width="46" customWidth="1"/>'
        '<col min="4" max="4" width="8" customWidth="1"/>'
        '<col min="5" max="6" width="16" customWidth="1"/>'
        "</cols>",
        "<sheetData>",
    ]
    for row_no, row in enumerate(rows, start=1):
        cells = []
        for col_no, value in enumerate(row, start=1):
            ref = f"{column_letter(col_no)}{row_no}"
            style = ' s="1"' if row_no == 1 else ""
            if value == "":
                cells.append(f'<c r="{ref}"{style}/>')
            elif row_no > 1 and col_no > 1 and NUMBER.match(value):
                cells.append(f'<c r="{ref}"><v>{value}</v></c>')
            else:
                cells.append(
                    f'<c r="{ref}"{style} t="inlineStr"><is>'
                    f'<t xml:space="preserve">{escape(value)}</t></is></c>'
                )
        parts.append(f'<row r="{row_no}">{"".join(cells)}</row>')
    parts.append("</sheetData></worksheet>")
    return "".join(parts)


def convert(csv_name):
    csv_path = HERE / csv_name
    with csv_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))
    xlsx_path = csv_path.with_suffix(".xlsx")
    with zipfile.ZipFile(xlsx_path, "w", zipfile.ZIP_DEFLATED) as book:
        book.writestr("[Content_Types].xml", CONTENT_TYPES)
        book.writestr("_rels/.rels", RELS)
        book.writestr("xl/workbook.xml", WORKBOOK)
        book.writestr("xl/_rels/workbook.xml.rels", WORKBOOK_RELS)
        book.writestr("xl/styles.xml", STYLES)
        book.writestr("xl/worksheets/sheet1.xml", sheet_xml(rows))
    print(f"{csv_path.name} -> {xlsx_path.name} ({len(rows)} rows)")


if __name__ == "__main__":
    convert("boq-clean.csv")
    convert("boq-dirty.csv")
