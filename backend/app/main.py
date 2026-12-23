from __future__ import annotations

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from .core import RAG, VectorStore, llm_provider


class QueryRequest(BaseModel):
    question: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[str]
    provider: str | None = None


app = FastAPI(title="QueryDocs", version="0.1.0")


def get_rag() -> RAG:
    """Lazily build (and cache) the RAG pipeline on first request.

    Using a dependency instead of startup logic keeps cold-start latency low on
    serverless/Render free-tier containers and avoids failing to boot when the
    embedding model is slow to load.
    """
    cached = getattr(app.state, "rag", None)
    if cached is None:
        store = VectorStore()
        store.load()
        cached = RAG(store)
        app.state.rag = cached
    return cached


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "provider": llm_provider()}


@app.post("/api/ingest")
def ingest(title: str = Form(...), file: UploadFile = File(...)):  # noqa: B008
    rag = get_rag()
    try:
        result = rag.ingest(title, file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "doc_id": result.doc_id,
        "chunks": result.chunks,
        "title": result.doc_id,
    }


@app.post("/api/query")
def query(req: QueryRequest) -> QueryResponse:
    rag: RAG = get_rag()
    result = rag.query(req.question)
    return QueryResponse(
        answer=result.answer, sources=result.sources, provider=result.provider
    )