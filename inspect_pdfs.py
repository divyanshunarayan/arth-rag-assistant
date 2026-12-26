
from pathlib import Path
import pymupdf

pdf_folder = Path("data/raw")
pdf_files = sorted(pdf_folder.glob("*.pdf"))

for pdf_path in pdf_files:
    print("\n" + "=" * 80)
    print(f"DOCUMENT: {pdf_path.name}")
    print("=" * 80)

    full_text = ""

    with pymupdf.open(pdf_path) as doc:
        for page_number, page in enumerate(doc, start=1):
            page_text = page.get_text()
            full_text += f"\n\n--- PAGE {page_number} ---\n\n"
            full_text += page_text

    print("Total characters:", len(full_text))
    print("Total words:", len(full_text.split()))

    print("\nFIRST 1000 CHARACTERS:\n")
    print(full_text[:1000])
