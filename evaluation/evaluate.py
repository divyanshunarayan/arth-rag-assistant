"""python evaluation/evaluate.py            retrieval only (free, no API calls)
python evaluation/evaluate.py --answers  also test Gemini's answers"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "app"))

from retriever import Retriever, expand, tokenize

QUESTIONS = json.loads((HERE / "test_questions.json").read_text(encoding="utf-8"))
RESULTS = HERE / "answer_results.json"


def normalise(text):
    return " ".join(text.replace("*", "").lower().split())


def is_relevant(chunk, item):
    if item["source"] and chunk["metadata"]["source"] != item["source"]:
        return False
    return all(normalise(e) in normalise(chunk["text"]) for e in item["evidence"])


def vector_only(r, question, k):
    vector = r.model.encode([expand(question)], normalize_embeddings=True).tolist()
    ids = r.collection.query(query_embeddings=vector, n_results=k)["ids"][0]
    return [r.chunks[i] for i in ids]


def keyword_only(r, question, k):
    scores = r.bm25.get_scores(tokenize(question))
    ranked = sorted(zip(r.ids, scores), key=lambda p: p[1], reverse=True)
    return [r.chunks[i] for i, _ in ranked[:k]]


def hybrid(r, question, k):
    return r.search(question, top_k=k)


def evaluate_retrieval(r):
    items = [q for q in QUESTIONS if q["answerable"]]
    print(f"\nRetrieval on {len(items)} answerable questions")
    print("method     K   Hit@K  Recall@K  Precision@K   MRR")
    for name, method in [("meaning", vector_only), ("keyword", keyword_only), ("hybrid", hybrid)]:
        for k in (4, 6):
            hit = recall = precision = mrr = 0
            misses = []
            for item in items:
                total = sum(is_relevant(c, item) for c in r.chunks.values())
                flags = [is_relevant(c, item) for c in method(r, item["question"], k)]
                if any(flags):
                    hit += 1
                    mrr += 1 / (flags.index(True) + 1)
                else:
                    misses.append(item["question"])
                recall += sum(flags) / total if total else 0
                precision += sum(flags) / k
            n = len(items)
            print(f"{name:9} {k:2}   {hit/n:.2f}    {recall/n:.2f}       {precision/n:.2f}       {mrr/n:.2f}")
            if name == "hybrid" and k == 6 and misses:
                print("   Missed:", *misses, sep="\n     - ")


def evaluate_answers():
    from llm_service import Assistant

    assistant = Assistant()
    done = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    for item in QUESTIONS:
        question = item["question"]
        if question in done:
            continue
        try:
            reply = assistant.ask(question)
        except Exception as error:
            print(f"Stopped: {error}\nRun the same command again to resume.")
            break
        if item["answerable"]:
            answer = normalise(reply["answer"])
            correct = reply["grounded"] and all(
                any(normalise(option) in answer for option in must.split("|"))
                for must in item["must_include"]
            )
            cited = item["source"] is None or any(
                s["document"] == item["source"] for s in reply["sources"]
            )
        else:
            correct, cited = not reply["grounded"], None
        done[question] = {"correct": correct, "cited": cited, **reply}
        RESULTS.write_text(json.dumps(done, ensure_ascii=False, indent=2), encoding="utf-8")
        print("PASS" if correct else "CHECK", question)
        time.sleep(5)  # stay within the free tier's per-minute limit

    answerable = [done[q["question"]] for q in QUESTIONS if q["answerable"] and q["question"] in done]
    others = [done[q["question"]] for q in QUESTIONS if not q["answerable"] and q["question"] in done]
    if answerable:
        cited = [x["cited"] for x in answerable if x["cited"] is not None]
        print(f"\nAnswer correctness: {sum(x['correct'] for x in answerable)}/{len(answerable)}")
        print(f"Correct document cited: {sum(cited)}/{len(cited)}")
    if others:
        print(f"Unanswerable questions refused: {sum(x['correct'] for x in others)}/{len(others)}")


if __name__ == "__main__":
    evaluate_retrieval(Retriever())
    if "--answers" in sys.argv:
        evaluate_answers()