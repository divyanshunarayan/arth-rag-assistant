import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from llm_service import Assistant

app = FastAPI(title="FinBase Customer Support Assistant")
assistant = Assistant()  # loads the model once, at startup


class Turn(BaseModel):
    question: str = Field(max_length=500)
    answer: str = Field(max_length=3000)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    history: list[Turn] = Field(default_factory=list, max_length=10)


@app.get("/api/health")
def health():
    return {"status": "ok", "chunks": len(assistant.retriever.chunks)}


@app.post("/api/chat")
def chat(request: ChatRequest):
    question = request.question.strip()
    if not question:
        raise HTTPException(422, "Please type a question.")
    history = [(t.question, t.answer) for t in request.history]
    try:
        return assistant.ask(question, history)
    except Exception:
        logging.exception("Chat request failed")
        raise HTTPException(503, "The assistant is busy. Please try again shortly.")


# In production FastAPI also serves the built React app
DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if DIST.exists():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")