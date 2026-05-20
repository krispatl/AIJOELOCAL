from __future__ import annotations

import hashlib
from typing import Iterable, List

import chromadb
import httpx

from .config import settings


class OllamaEmbeddingFunction:
    def __init__(self, base_url: str, model: str):
        self.base_url = base_url.rstrip("/")
        self.model = model

    def __call__(self, input: Iterable[str]) -> List[List[float]]:
        texts = list(input)
        out: List[List[float]] = []
        with httpx.Client(timeout=120) as client:
            for text in texts:
                r = client.post(
                    f"{self.base_url}/api/embeddings",
                    json={"model": self.model, "prompt": text},
                )
                r.raise_for_status()
                payload = r.json()
                out.append(payload["embedding"])
        return out


class VectorStore:
    def __init__(self):
        settings.vector_db_path.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(settings.vector_db_path))
        self.embed_fn = OllamaEmbeddingFunction(
            base_url=settings.OLLAMA_BASE_URL,
            model=settings.OLLAMA_EMBED_MODEL,
        )
        self.col = self.client.get_or_create_collection(
            name=settings.VECTOR_COLLECTION_NAME,
            embedding_function=self.embed_fn,
        )

    @staticmethod
    def stable_id(source_path: str, chunk_index: int, text: str) -> str:
        digest = hashlib.sha1(f"{source_path}::{chunk_index}::{text}".encode("utf-8")).hexdigest()
        return digest

    def add_documents(self, docs):
        if not docs:
            return 0
        self.col.upsert(
            ids=[d["id"] for d in docs],
            documents=[d["text"] for d in docs],
            metadatas=[d["meta"] for d in docs],
        )
        return len(docs)

    def query(self, text, k=5):
        result = self.col.query(query_texts=[text], n_results=k)
        docs = result.get("documents", [[]])[0]
        metas = result.get("metadatas", [[]])[0]
        return list(zip(docs, metas))

    def count(self) -> int:
        return self.col.count()


vector_store = VectorStore()
