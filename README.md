# FinBase Customer Support Assistant

A Retrieval-Augmented Generation (RAG) assistant that answers customer questions from six FinBase policy PDFs, cites its sources and says so when it cannot find an answer.

**Live app:** https://arth-rag-assistant.onrender.com/
**API docs:** https://arth-rag-assistant.onrender.com/docs

> Hosted on a free tier. The first load may take about a minute.

## Features

- Answers grounded in retrieved policy text, with document, page and section citations
- Hybrid retrieval (semantic and BM25 keyword search)
- Follow-up questions using recent conversation history
- Refusal when the answer is not in the documents
- Retry, timeout and fallback model for LLM calls

## Architecture

```mermaid
flowchart TD
  subgraph Ingestion[Ingestion, run at build time]
    A[6 PDFs] --> B[PyMuPDF extraction and cleaning]
    B --> C[Section and FAQ chunking]
    C --> D[MiniLM embeddings on ONNX Runtime]
    D --> E[(ChromaDB)]
  end
  subgraph Query[Each question]
    U[React chat page] --> F[FastAPI /api/chat]
    F --> G[Rewrite follow-up]
    G --> H[Hybrid retrieval: vector + BM25]
    E --> H
    H --> I[Gemini with grounding prompt]
    I --> J[Answer + citations from metadata]
    J --> U
  end
```

## Technology

| Part | Choice |
|---|---|
| Backend | Python, FastAPI |
| Frontend | React (Vite) |
| PDF processing | PyMuPDF |
| Embeddings | all-MiniLM-L6-v2 (384 dimensions), ONNX Runtime |
| Vector database | ChromaDB, cosine distance |
| Keyword search | BM25 (rank-bm25) |
| LLM | gemini-3.5-flash-lite, fallback gemma-4-31b-it |
| Hosting | Render |

## Pipeline

**Embeddings.** Chunks and questions are embedded with all-MiniLM-L6-v2, run on ONNX Runtime through ChromaDB instead of Sentence Transformers. This avoids loading PyTorch, so the app runs on a free 512 MB server.

**Extraction.** The PDFs show a black square in place of the rupee symbol, which extracts as the letter `I`. It is converted to `₹` only when drawn in the ZapfDingbats font, so real text is untouched. Table rows are kept together.

**Chunking.** Text is split by section and FAQ (800 characters, 120 overlap for long sections). Repeated FAQs within a document are removed, giving 308 chunks. Each stores source, category, section and page range.

**Retrieval.** Vector and BM25 results (20 each) are merged with Reciprocal Rank Fusion and the top 6 are used. "FD" and loan-closure wording are expanded to the policy's terms.

**Grounding.** The model may use only the retrieved passages and returns the passage numbers it used. Citations are built from stored metadata, not model text. An answer without a citation is not shown.

## API

`POST /api/chat`

```json
{"question": "What about senior citizens?",
 "history": [{"question": "What is the 1 year FD rate?", "answer": "7.50% p.a."}]}
```

The response has `answer`, `grounded` and `sources` (`document`, `section`, `page_start`, `page_end`).

`GET /api/health` returns the status and number of indexed chunks.

## Run locally

Needs Python 3.14, Node.js and a Gemini API key.

```bash
git clone https://github.com/divyanshunarayan/arth-rag-assistant.git
cd arth-rag-assistant
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app/load_documents.py
python app/chunk_documents.py
python app/build_index.py
```

Copy `.env.example` to `.env` and add your key:

| Variable | Purpose |
|---|---|
| `GEMINI_API_KEY` | Required |
| `GEMINI_MODEL` | Main model |
| `GEMINI_FALLBACK_MODEL` | Used when the main model is unavailable |

Then run in two terminals:

```bash
uvicorn main:app --app-dir app --reload
```

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

## Evaluation

27 questions: 25 answerable and 2 unanswerable.

```bash
python evaluation/evaluate.py             # retrieval
python evaluation/evaluate.py --answers   # answers (uses the API)
```

| Method | K | Hit@K | Recall@K | Precision@K | MRR |
|---|---|---|---|---|---|
| Meaning | 4 | 0.92 | 0.85 | 0.40 | 0.83 |
| Meaning | 6 | 0.96 | 0.89 | 0.28 | 0.84 |
| Keyword | 4 | 0.92 | 0.84 | 0.40 | 0.83 |
| Keyword | 6 | 0.96 | 0.87 | 0.28 | 0.83 |
| Hybrid | 4 | 0.96 | 0.87 | 0.41 | 0.82 |
| **Hybrid** | **6** | **1.00** | **0.94** | 0.31 | 0.82 |

| Answer metric | Result |
|---|---|
| Correct answers | 25/25 |
| Correct document cited | 25/25 |
| Unanswerable questions refused | 2/2 |

**Improvements made through testing**

- Adding loan-closure wording raised Hybrid Hit@6 from 0.96 to 1.00.
- Fixing citation parsing (the model returned numbers as text) raised correct answers from 20/25 to 25/25.

## Limitations

- The test set is small, written close to the documents' wording, and one retrieval fix was tuned on it. Real-world accuracy will likely be lower.
- Answer checks match key figures and the cited document, not every claim.
- A page range marks the whole section, not the exact line.
- The personal loan fee table prints the cancellation fee as "₹1,00,0". It appears malformed and is kept as in the source.
- Some FAQs refer to the wrong section number. Citations use the section where the text actually appears.
- The rupee rule assumes the symbol font is used only for rupees, which holds for these PDFs.
- Conversation history lives in the browser and is lost on refresh.

## Future improvements

A reranker, a larger paraphrased test set, streaming responses and automated unit tests.