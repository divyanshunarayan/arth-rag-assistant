import json
import re
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter

ROOT = Path(__file__).resolve().parent.parent
INPUT_FILE = ROOT / "data" / "processed" / "documents.json"
OUTPUT_FILE = ROOT / "data" / "processed" / "chunks.json"

SECTION = re.compile(r"^Section (\d+|[A-Z]+-EXT-\d+):")
FAQ = re.compile(r"^Q\d{3}:")

splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=120)


def split_into_blocks(pages):
    """Group lines into one block per section or FAQ, even across pages."""
    blocks, block, section = [], None, "Document Overview"
    for page in pages:
        meta = page["metadata"]
        for line in page["text"].split("\n"):
            if line.startswith("• [Section"):   # table of contents
                continue
            if SECTION.match(line):
                section, block = line, None
            elif FAQ.match(line):
                block = None
            if block is None or block["source"] != meta["source"]:
                block = {"source": meta["source"], "category": meta["category"],
                         "page_start": meta["page"], "page_end": meta["page"],
                         "section": section, "lines": []}
                blocks.append(block)
            block["lines"].append(line)
            block["page_end"] = meta["page"]
    return blocks


def faq_key(text):
    """Same question and answer = same key, ignoring numbering and codes."""
    text = " ".join(text.split()).split("[Reference")[0]
    text = re.sub(r"^Q\d{3}:\s*", "", text)
    return re.sub(r"\([^()]*\d+\)", "", text).lower()


def create_chunks(blocks):
    chunks, seen, skipped = [], set(), 0
    for block in blocks:
        text = "\n".join(block.pop("lines")).strip()
        if FAQ.match(text):
            key = (block["source"], faq_key(text))
            if key in seen:
                skipped += 1
                continue
            seen.add(key)
        for piece in splitter.split_text(text):
            if not piece.startswith(block["section"]):
                piece = f"{block['section']}\n{piece}"
            chunks.append({"id": f"chunk_{len(chunks):04d}", "text": piece,
                           "metadata": dict(block)})
    return chunks, skipped


def main():
    pages = json.loads(INPUT_FILE.read_text(encoding="utf-8"))
    chunks, skipped = create_chunks(split_into_blocks(pages))
    OUTPUT_FILE.write_text(json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Total chunks:", len(chunks))
    print("Duplicate FAQs skipped:", skipped)


if __name__ == "__main__":
    main()