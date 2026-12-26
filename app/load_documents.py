import json, re
from pathlib import Path
import pymupdf

ROOT = Path(__file__).resolve().parent.parent
PDF_FOLDER = ROOT / "data" / "raw"
OUTPUT_FILE = ROOT / "data" / "processed" / "documents.json"

CATEGORIES = {
    "sample_1.pdf": "fixed_deposits_wealth",
    "sample_2.pdf": "payments_upi",
    "sample_3.pdf": "credit_cards",
    "sample_4.pdf": "savings_banking",
    "sample_5.pdf": "personal_loans",
    "sample_6.pdf": "kyc_security",
}

def clean_text(text):
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def read_text(page, area):
    """Text inside an area. The rupee symbol is stored as a square in the
    ZapfDingbats font, so only characters in that font are converted."""
    lines = []
    for block in page.get_text("dict", clip=area)["blocks"]:
        for line in block.get("lines", []):
            lines.append("".join(
                "₹" * len(span["text"]) if span["font"] == "ZapfDingbats"
                else span["text"]
                for span in line["spans"]
            ))
    return "\n".join(lines).strip()


def page_text(page):
    """Page text in reading order, with each table kept as rows: cell | cell"""
    tables = page.find_tables().tables
    parts = []
    for table in tables:
        rows = [
            " | ".join(" ".join(read_text(page, cell).split()) if cell else ""
                       for cell in row.cells)
            for row in table.rows
        ]
        parts.append((table.bbox[1], "\n".join(rows)))
    for x0, y0, x1, y1, *_ in page.get_text("blocks"):
        centre = pymupdf.Point((x0 + x1) / 2, (y0 + y1) / 2)
        if not any(centre in pymupdf.Rect(t.bbox) for t in tables):
            parts.append((y0, read_text(page, (x0, y0, x1, y1))))
    return "\n".join(text for _, text in sorted(parts, key=lambda p: p[0]))


def extract_documents():
    documents = []
    pdf_files = sorted(PDF_FOLDER.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {PDF_FOLDER}")
    for pdf_path in pdf_files:
        print(f"Processing: {pdf_path.name}")
        with pymupdf.open(pdf_path) as pdf:
            for page_number, page in enumerate(pdf, start=1):
                documents.append({
                    "text": clean_text(page_text(page)),
                    "metadata": {
                        "source": pdf_path.name,
                        "category": CATEGORIES.get(pdf_path.name, "unknown"),
                        "page": page_number,
                    },
                })
    return documents

def main():
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    documents = extract_documents()
    OUTPUT_FILE.write_text(json.dumps(documents, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Pages:", len(documents))

if __name__ == "__main__":
    main()