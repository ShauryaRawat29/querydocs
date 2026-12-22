"""End-to-end smoke test against the FastAPI app using FastAPI's TestClient.

Run from the repo root:  python scripts/smoke.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.main import app
from fastapi.testclient import TestClient

DOC = (
    "Quantum computing uses qubits. A qubit can be in a superposition of 0 and 1. "
    "Major companies like IBM and Google are building quantum computers."
)

with TestClient(app) as c:
    health = c.get("/api/health")
    print("health:", health.status_code, health.json())

    q_empty = c.post("/api/query", json={"question": "what is a qubit"})
    print("query-empty:", q_empty.status_code, q_empty.json())

    ing = c.post(
        "/api/ingest",
        data={"title": "quantum"},
        files={"file": ("sample.txt", DOC.encode(), "text/plain")},
    )
    print("ingest:", ing.status_code, ing.json())

    q = c.post("/api/query", json={"question": "What are qubits and which companies build quantum computers?"})
    out = q.json()
    print("query:", q.status_code)
    print("provider:", out.get("provider"))
    print("answer:", out.get("answer"))
    print("sources:", len(out.get("sources", [])))

    assert health.status_code == 200
    assert q_empty.status_code == 200
    assert ing.status_code == 200
    assert q.status_code == 200
    assert out.get("sources"), "expected at least one retrieved source"
