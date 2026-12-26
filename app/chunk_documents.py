
import json
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter


# Project paths
INPUT_FILE = Path("data/processed/documents.json")
OUTPUT_FILE = Path("data/processed/chunks.json")

# Initial chunking configuration
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150


def load_documents():
    """Load page-level documents from JSON."""

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def create_chunks(documents):
    """Split page-level documents into smaller chunks."""

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", " ", ""],
        length_function=len,
    )

    chunks = []

    for document in documents:

        text = document["text"]
        metadata = document["metadata"]

        text_chunks = splitter.split_text(text)

        for chunk_index, chunk_text in enumerate(text_chunks):

            chunk = {
                "id": (
                    f"{Path(metadata['source']).stem}"
                    f"_p{metadata['page']}"
                    f"_c{chunk_index}"
                ),
                "text": chunk_text,
                "metadata": {
                    **metadata,
                    "chunk_index": chunk_index,
                },
            }

            chunks.append(chunk)

    return chunks


def main():

    documents = load_documents()
    chunks = create_chunks(documents)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(chunks, file, ensure_ascii=False, indent=2)

    chunk_lengths = [len(chunk["text"]) for chunk in chunks]

    print("\nChunking completed!")
    print("Pages processed:", len(documents))
    print("Total chunks:", len(chunks))
    print("Average chunk length:", round(sum(chunk_lengths) / len(chunk_lengths)))
    print("Shortest chunk:", min(chunk_lengths))
    print("Longest chunk:", max(chunk_lengths))
    print("Saved to:", OUTPUT_FILE)

    print("\nFirst chunk preview:\n")
    print(chunks[0]["text"])

    print("\nFirst chunk metadata:")
    print(chunks[0]["metadata"])


if __name__ == "__main__":
    main()
