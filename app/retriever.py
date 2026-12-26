import re

import chromadb
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

from build_index import COLLECTION, DB_PATH, MODEL_NAME


STOPWORDS = set(
    "a an the is are am was to of for in on my i me what which how does do "
    "if it and or can with be".split()
)


def expand(text):
    """Add the policy's wording to the way customers usually ask."""
    text = re.sub(r"\bFDs?\b", "Fixed Deposit", text, flags=re.IGNORECASE)
    closing = re.search(r"\b(clos\w+|pay(ing)? off|repay\w* early)\b", text, re.IGNORECASE)
    if closing and re.search(r"\bloan\b", text, re.IGNORECASE):
        text += " (foreclosure charge)"
    return text


def tokenize(text):
    words = re.findall(r"₹?\w+(?:[.,]\d+)*%?", expand(text).lower())
    # Drop filler words and treat "deposits" the same as "deposit"
    return [
        w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
        for w in words if w not in STOPWORDS
    ]


class Retriever:
    def __init__(self):
        self.model = SentenceTransformer(MODEL_NAME)
        client = chromadb.PersistentClient(path=str(DB_PATH))
        self.collection = client.get_collection(COLLECTION)
        data = self.collection.get(include=["documents", "metadatas"])
        self.chunks = {
            i: {"id": i, "text": t, "metadata": m}
            for i, t, m in zip(data["ids"], data["documents"], data["metadatas"])
        }
        self.ids = list(self.chunks)
        self.bm25 = BM25Okapi([tokenize(self.chunks[i]["text"]) for i in self.ids])

    def search(self, question, top_k=6, candidates=20):
        # 1. Meaning-based search
        vector = self.model.encode([expand(question)], normalize_embeddings=True).tolist()
        result = self.collection.query(query_embeddings=vector, n_results=candidates)
        vector_ids = result["ids"][0]
        distances = dict(zip(vector_ids, result["distances"][0]))

        # 2. Keyword search
        scores = self.bm25.get_scores(tokenize(question))
        ranked = sorted(zip(self.ids, scores), key=lambda p: p[1], reverse=True)
        keyword_ids = [i for i, score in ranked[:candidates] if score > 0]

        # 3. Merge the two rankings (Reciprocal Rank Fusion)
        fused = {}
        for ranking in (vector_ids, keyword_ids):
            for rank, chunk_id in enumerate(ranking, start=1):
                fused[chunk_id] = fused.get(chunk_id, 0) + 1 / (60 + rank)

        best = sorted(fused, key=fused.get, reverse=True)[:top_k]
        return [
            {
                **self.chunks[i],
                "distance": distances.get(i),
                "vector_rank": vector_ids.index(i) + 1 if i in vector_ids else None,
                "keyword_rank": keyword_ids.index(i) + 1 if i in keyword_ids else None,
            }
            for i in best
        ]


if __name__ == "__main__":
    retriever = Retriever()
    while question := input("\nQuestion (Enter to quit): ").strip():
        for hit in retriever.search(question):
            meta = hit["metadata"]
            print(f"  {meta['source']} p{meta['page_start']}  {meta['section'][:45]}  "
                  f"(meaning #{hit['vector_rank']}, keyword #{hit['keyword_rank']})")