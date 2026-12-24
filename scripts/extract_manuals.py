"""Extract page text from the PDFs in data/raw/manuals into one JSONL file per manual.

A PDF that was already extracted is skipped, so adding a manual only reads the new one.
"""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from pypdf import PdfReader

FOLDER = Path(__file__).resolve().parents[1] / "data" / "raw" / "manuals"


def extract(pdf: Path) -> str:
    target = pdf.with_suffix(".jsonl")
    if target.exists() and target.stat().st_mtime >= pdf.stat().st_mtime:
        return f"{pdf.stem}: already done"
    # Written under another name first, so a stopped run never leaves half a manual behind.
    partial = target.with_suffix(".partial")
    with partial.open("w", encoding="utf-8") as out:
        pages = PdfReader(pdf).pages
        for number, page in enumerate(pages, 1):
            text = " ".join((page.extract_text() or "").split())
            out.write(json.dumps({"doc": pdf.stem, "page": number, "text": text}) + "\n")
    partial.replace(target)
    return f"{pdf.stem}: {len(pages)} pages"


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        print(*pool.map(extract, sorted(FOLDER.glob("*.pdf"))), sep="\n")
