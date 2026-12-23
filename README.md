# QueryDocs

**Stage:** Maintain

> AI/RAG document Q&A — upload a PDF, DOCX, TXT, or MD file and ask grounded questions.
> FastAPI backend + Next.js 15 (App Router, JavaScript) frontend. **Works with zero API keys.**

## Features

- **Retrieval-Augmented Generation, extractive by default**: documents are chunked, embedded with `all-MiniLM-L6-v2`, and stored in a FAISS index. With no API key set, the answer is the retrieved context excerpt (up to 1,200 characters).
- **Optional LLM synthesis**: set a free Groq or OpenAI key and an LLM answers using only the retrieved context (the system prompt restricts it to the provided context).
- **Sources in the API and UI**: every query response includes the retrieved passages in `sources`; the chat UI lists them under a collapsible "N sources" section.
- **Zero-key mode**: no outbound LLM requests are made unless `GROQ_API_KEY` or `OPENAI_API_KEY` is set.

## Stack

- **Backend**: Python 3.12 · FastAPI · uvicorn · pydantic-settings · sentence-transformers (`all-MiniLM-L6-v2`) · FAISS (`faiss-cpu`) · pypdf · python-docx · httpx
- **Frontend**: Next.js 15 (App Router) · React 18 · plain JavaScript (`.jsx`) · hand-written CSS (no TypeScript, no UI library)

## Local development

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
# -> http://localhost:8000  (Swagger UI at /docs)
```

`requirements.txt` pulls a default PyTorch wheel. For a smaller CPU-only install, run
`pip install torch --index-url https://download.pytorch.org/whl/cpu` before installing the requirements (the Dockerfile does this).

### Frontend

```bash
cd frontend
npm install
npm run dev
# -> http://localhost:3000  (next.config.mjs proxies /api/* to http://localhost:8000)
```

## Tests

```bash
# from the repo root, with backend requirements installed
python -m pip install -r backend/requirements-dev.txt
pytest
```

`pytest.ini` points pytest at `backend/app/tests` (6 unit tests: chunking, TXT/DOCX extraction, rejection of unsupported file types, corrupt-index recovery).

`scripts/smoke.py` is an end-to-end check through FastAPI's `TestClient`: health, query before ingest, TXT ingest, and a grounded query with retrieved sources.

```bash
python scripts/smoke.py
```

Only `scripts/smoke.py` writes to the local FAISS index at `INDEX_PATH` (default `/tmp/querydocs/faiss_index`); the unit tests do not touch it. Re-running the smoke script appends the sample document again.

## API

- `GET /api/health` → `{"ok": true, "provider": null | "groq" | "openai"}`
- `POST /api/ingest` — multipart `title` + `file` (PDF, DOCX, TXT, MD) → `{"doc_id", "chunks", "title"}`
- `POST /api/query` — `{"question": "..."}` → `{"answer", "sources", "provider"}`

Unsupported upload extensions return `400`.

## Index persistence

After every ingest the FAISS index (`index.faiss`) and chunk metadata (`meta.pkl`) are written to `INDEX_PATH` (`/tmp/querydocs/faiss_index` by default) and reloaded on startup. On Render's free tier `/tmp` lasts only for the life of the container, so **re-ingest after a restart or redeploy**. A corrupt or incompatible cached index is ignored instead of crashing the app.

## Optional environment variables

```
GROQ_API_KEY=...   # Llama 3 synthesis via Groq (free tier available)
OPENAI_API_KEY=... # gpt-4o-mini synthesis via OpenAI
INDEX_PATH=...     # optional index directory override
```

With neither key set, document text never leaves the server and answers are extractive.

## Limitations

- Demo-grade: one shared in-memory FAISS index for all users, no auth or per-user tenancy.
- DOCX extraction reads paragraphs and tables; scanned PDFs need OCR and are not supported.
- Extractive answers are raw retrieved context, not prose summaries.

## Deployment

See [`DEPLOY.md`](DEPLOY.md) — backend on Render (free Docker web service), frontend on Vercel (free), both with zero API keys.
