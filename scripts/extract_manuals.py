"""Extract page text from the PDFs in data/raw/manuals into one JSONL file per manual."""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from pypdf import PdfReader

FOLDER = Path(__file__).resolve().parents[1] / "data" / "raw" / "manuals"


def extract(pdf: Path) -> str:
    with pdf.with_suffix(".jsonl").open("w", encoding="utf-8") as out:
        pages = PdfReader(pdf).pages
        for number, page in enumerate(pages, 1):
            text = " ".join((page.extract_text() or "").split())
            out.write(json.dumps({"doc": pdf.stem, "page": number, "text": text}) + "\n")
    return f"{pdf.stem}: {len(pages)} pages"


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        print(*pool.map(extract, sorted(FOLDER.glob("*.pdf"))), sep="\n")
