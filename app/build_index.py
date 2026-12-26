import json
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent.parent
CHUNKS_FILE = ROOT / "data" / "processed" / "chunks.json"
DB_PATH = ROOT / "vector_store"
COLLECTION = "finbase"
MODEL_NAME = "all-MiniLM-L6-v2"


def build_index(model):
    chunks = json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))
    client = chromadb.PersistentClient(path=str(DB_PATH))

    # Rebuild from scratch so running this twice never creates duplicates
    if COLLECTION in [c.name for c in client.list_collections()]:
        client.delete_collection(COLLECTION)
    collection = client.create_collection(
        COLLECTION, metadata={"hnsw:space": "cosine"}
    )

    texts = [c["text"] for c in chunks]
    vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=True)

    collection.add(
        ids=[c["id"] for c in chunks],
        documents=texts,
        embeddings=vectors.tolist(),
        metadatas=[c["metadata"] for c in chunks],
    )
    print("Chunks stored:", collection.count())
    print("Vector size:", vectors.shape[1])
    return collection


def search(collection, model, question, top_k=4):
    vector = model.encode([question], normalize_embeddings=True).tolist()
    result = collection.query(query_embeddings=vector, n_results=top_k)

    print(f"\nQ: {question}")
    for meta, distance in zip(result["metadatas"][0], result["distances"][0]):
        print(f"  {distance:.3f}  {meta['source']} p{meta['page_start']}  "
              f"{meta['section'][:60]}")


def main():
    model = SentenceTransformer(MODEL_NAME)
    collection = build_index(model)

    for question in [
        "What is the minimum FD deposit?",
        "How long does UPI auto-reversal take?",
        "What is the loan foreclosure charge?",
        "Which documents are accepted for KYC?",
    ]:
        search(collection, model, question)


if __name__ == "__main__":
    main()