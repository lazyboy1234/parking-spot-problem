"""Poppler preflight. Compare every header and row literally, ignoring layout spaces only."""

import json
import re
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET


def run(folder, pdf=None):
    folder = Path(folder)
    pdf = Path(pdf) if pdf else folder / "quantpedia_2027_v2_submission.pdf"

    def call(command, *opts):
        return subprocess.check_output(
            [command, *opts, str(pdf), *(["-"] if command == "pdftotext" else [])],
            text=True,
        )

    tables = json.loads((folder / "tables.json").read_text())
    meta = json.loads((folder / "metadata.json").read_text())
    raw = call("pdftotext", "-layout")
    assert not set("\u2013\u2014\ufffd") & set(raw)
    pages = raw.rstrip().split("\f")
    assert len(pages) == 14, len(pages)
    first = " ".join(re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "-", pages[0]).split())
    for k in ("title", "byline", "abstract", "disclosure"):
        assert meta[k] in first, k
    assert len(re.findall(r"\bTABLE +[0-9]+\b", raw)) == len(tables) == 13
    count = 0
    for t in tables:
        lines = [
            " ".join(line.split())
            for line in pages[t["page"] - 1].splitlines()
            if line.strip()
        ]
        heading = next(
            i for i, x in enumerate(lines) if x.startswith(f"TABLE {t['number']} ")
        )
        assert lines[heading] == f"TABLE {t['number']} " + t["title"], lines[heading]
        for i, cells in enumerate(t["cells"], start=1):
            got = lines[heading + i]
            expected = " ".join(cells)
            assert got == expected, (t["number"], i, expected, got)
            count += len(cells)
        print(
            f"Page {t['page']:2}, table {t['number']:2}: header + {len(t['cells']) - 1:2} rows in order"
        )
    bbox = ET.fromstring(call("pdftotext", "-bbox"))
    extents = []
    for page in bbox.findall(".//{*}page"):
        assert (float(page.attrib["width"]), float(page.attrib["height"])) == (612, 792)
        for word in page.findall(".//{*}word"):
            x0, y0, x1, y1 = (
                float(word.get(k)) for k in ("xMin", "yMin", "xMax", "yMax")
            )
            assert 50 < x0 < x1 < 562 and 30 < y0 < y1 < 779, (
                word.text,
                x0,
                y0,
                x1,
                y1,
            )
            extents.append((x0, y0, x1, y1))
    images = call("pdfimages", "-list")
    assert len(images.strip().splitlines()) == 2, images
    fonts = call("pdffonts").strip().splitlines()[2:]
    assert fonts and all(re.search(r"yes\s+yes\s+yes", line) for line in fonts), fonts
    print(
        "Verified title, byline, abstract and disclosure. No en/em dashes or replacement marks."
    )
    print(
        len(tables),
        "tables;",
        sum(len(t["cells"]) - 1 for t in tables),
        "data rows;",
        count,
        "cells including headings. Exact lines after layout-space normalization.",
    )
    print(
        len(pages),
        "Letter pages;",
        len(extents),
        "bounded word boxes;",
        len(fonts),
        "embedded subset fonts with Unicode; 0 raster images.",
    )
    print("Visual page review remains a separate step.")


if __name__ == "__main__":
    run(*sys.argv[1:])
