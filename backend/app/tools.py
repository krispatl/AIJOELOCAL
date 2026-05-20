from __future__ import annotations

from pathlib import Path

from .document_loader import load_document_text, supported_files
from .vector_store import vector_store


def chunk_text(text, chunk_size=1200, overlap=150):
    chunks = []
    i = 0
    while i < len(text):
        chunks.append(text[i:i + chunk_size])
        i += max(1, chunk_size - overlap)
    return chunks


def ingest_knowledge_folder(folder):
    base = Path(folder)
    if not base.exists():
        return [], 0

    ingested = []
    docs = []
    for p in supported_files(base):
        text = load_document_text(p)
        if not text:
            continue
        ingested.append(str(p))
        rel_path = str(p.relative_to(base)) if p.is_relative_to(base) else str(p)
        for idx, ch in enumerate(chunk_text(text)):
            docs.append({
                "id": vector_store.stable_id(str(p), idx, ch),
                "text": ch,
                "meta": {
                    "source": p.name,
                    "path": str(p),
                    "relative_path": rel_path,
                    "chunk_index": idx,
                },
            })

    count = vector_store.add_documents(docs)
    return ingested, count
