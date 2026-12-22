from __future__ import annotations

import io
from types import SimpleNamespace

import pytest
from docx import Document

from backend.app.core import VectorStore, chunk_text, extract_text, settings


def _upload(raw: bytes, filename: str):
    return SimpleNamespace(file=io.BytesIO(raw), filename=filename)


def test_chunk_text_splits_long_text():
    text = "word " * 100
    chunks = chunk_text(text, size=20, overlap=5)
    assert len(chunks) >= 2
    assert all(len(c.split()) <= 20 for c in chunks)


def test_chunk_text_handles_empty():
    assert chunk_text("", size=10, overlap=2) == []


def test_extract_text_reads_plain_text():
    assert extract_text(_upload(b"hello world", "notes.md")) == "hello world"


def test_extract_text_reads_docx_paragraphs_and_tables():
    doc = Document()
    doc.add_paragraph("QueryDocs supports DOCX files.")
    table = doc.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "Table evidence"
    buf = io.BytesIO()
    doc.save(buf)

    text = extract_text(_upload(buf.getvalue(), "report.DOCX"))

    assert "QueryDocs supports DOCX files." in text
    assert "Table evidence" in text


def test_extract_text_rejects_unsupported_type():
    with pytest.raises(ValueError, match="Unsupported file type"):
        extract_text(_upload(b"binary", "slides.ppt"))


def test_load_ignores_corrupt_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "index_path", str(tmp_path))
    (tmp_path / "index.faiss").write_bytes(b"not an index")
    (tmp_path / "meta.pkl").write_bytes(b"not a pickle")
    store = VectorStore.__new__(VectorStore)
    store._index = None
    store._metas = []

    assert store.load() is False
