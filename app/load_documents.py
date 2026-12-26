import json
import re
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
    # These PDFs extract the rupee symbol as "I", e.g. I50,000
    text = re.sub(r"(?<![A-Za-z0-9])I(?=\d)", "₹", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_tables(page):
    """One string per table, one line per row: cell | cell | cell"""
    tables = []
    for table in page.find_tables().tables:
        rows = [
            " | ".join(" ".join((cell or "").split()) for cell in row)
            for row in table.extract()
        ]
        tables.append(clean_text("\n".join(rows)))
    return tables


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
                    "text": clean_text(page.get_text()),
                    "tables": extract_tables(page),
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
    OUTPUT_FILE.write_text(
        json.dumps(documents, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("Pages:", len(documents))
    print("Tables:", sum(len(d["tables"]) for d in documents))


if __name__ == "__main__":
    main()