
import json
import re
from pathlib import Path

import pymupdf


# Project paths
PDF_FOLDER = Path("data/raw")
OUTPUT_FOLDER = Path("data/processed")
OUTPUT_FILE = OUTPUT_FOLDER / "documents.json"


def clean_text(text):
    """Clean extracted PDF text without removing meaningful content."""

    # Normalize line endings
    text = text.replace("\r\n", "\n")

    # Remove excessive spaces and tabs
    text = re.sub(r"[ \t]+", " ", text)

    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def extract_documents():
    documents = []

    pdf_files = sorted(PDF_FOLDER.glob("*.pdf"))

    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {PDF_FOLDER}")

    for pdf_path in pdf_files:

        print(f"Processing: {pdf_path.name}")

        with pymupdf.open(pdf_path) as pdf:

            for page_number, page in enumerate(pdf, start=1):

                text = clean_text(page.get_text())

                if not text:
                    print(f"Warning: Empty page {page_number} in {pdf_path.name}")
                    continue

                document = {
                    "text": text,
                    "metadata": {
                        "source": pdf_path.name,
                        "page": page_number,
                        "total_pages": len(pdf),
                    },
                }

                documents.append(document)

    return documents


def main():

    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

    documents = extract_documents()

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(documents, file, ensure_ascii=False, indent=2)

    print("\nExtraction completed!")
    print("Total pages extracted:", len(documents))
    print("Saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
