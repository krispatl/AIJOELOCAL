from __future__ import annotations

import logging
from typing import List, Tuple

import httpx
from openai import OpenAI

from .config import settings
from .vector_store import vector_store

logger = logging.getLogger("ai_joe.retrieval")


def _client() -> OpenAI:
    return OpenAI(api_key=settings.OPENAI_API_KEY, base_url=settings.OPENAI_BASE_URL)


def retrieve_local(query: str, k: int | None = None) -> List[Tuple[str, str]]:
    k = k or settings.LOCAL_TOP_K
    rows = vector_store.query(query, k=k)
    out: List[Tuple[str, str]] = []
    for doc, meta in rows:
        src = meta.get("source", "local_unknown") if meta else "local_unknown"
        out.append((doc, f"local:{src}"))
    return out


def _extract_remote_hits(payload: dict) -> List[Tuple[str, str]]:
    out: List[Tuple[str, str]] = []
    for item in payload.get("data", []) or []:
        filename = item.get("filename") or item.get("file_id") or "remote_unknown"
        content_blocks = item.get("content") or []
        text_parts = []
        for block in content_blocks:
            if isinstance(block, dict):
                t = block.get("text")
                if t:
                    text_parts.append(t)
        text = "\n".join(text_parts).strip()
        if text:
            out.append((text, f"remote:{filename}"))
    return out


def _remote_via_http(query: str, k: int, vs_id: str) -> List[Tuple[str, str]]:
    if not settings.OPENAI_API_KEY:
        return []

    url = f"{settings.OPENAI_BASE_URL.rstrip('/')}/vector_stores/{vs_id}/search"
    headers = {
        "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
        "Content-Type": "application/json",
        "OpenAI-Beta": "assistants=v2",
    }
    body = {"query": query, "max_num_results": k}

    with httpx.Client(timeout=30) as client:
        r = client.post(url, headers=headers, json=body)
        if r.status_code >= 400:
            logger.warning("Remote HTTP retrieval failed (%s): %s", r.status_code, r.text)
            return []
        data = r.json()
        return _extract_remote_hits(data)


def retrieve_remote(query: str, k: int | None = None) -> List[Tuple[str, str]]:
    if not settings.OPENAI_VECTOR_STORE_ID:
        return []

    k = k or settings.REMOTE_TOP_K
    vs_id = settings.OPENAI_VECTOR_STORE_ID

    # Try SDK helper first when available
    try:
        client = _client()
        vs_api = getattr(client, "vector_stores", None)
        if vs_api is None and hasattr(client, "beta"):
            vs_api = getattr(client.beta, "vector_stores", None)

        if vs_api is not None and hasattr(vs_api, "search"):
            result = vs_api.search(vector_store_id=vs_id, query=query, max_num_results=k)
            payload = {"data": []}
            for item in getattr(result, "data", []) or []:
                payload["data"].append({
                    "filename": getattr(item, "filename", None),
                    "file_id": getattr(item, "file_id", None),
                    "content": [{"text": getattr(p, "text", "")} for p in (getattr(item, "content", []) or [])],
                })
            hits = _extract_remote_hits(payload)
            if hits:
                return hits
    except Exception as exc:
        logger.warning("SDK remote retrieval failed: %s", exc)

    # Fallback to direct HTTP API
    return _remote_via_http(query, k, vs_id)


def retrieve_hybrid(query: str, mode: str | None = None) -> List[Tuple[str, str]]:
    mode = (mode or settings.RETRIEVAL_MODE).lower()
    items: List[Tuple[str, str]] = []

    if mode in ("local", "hybrid"):
        items.extend(retrieve_local(query))
    if mode in ("remote", "hybrid"):
        items.extend(retrieve_remote(query))

    seen = set()
    deduped: List[Tuple[str, str]] = []
    for text, src in items:
        key = (src, text[:120])
        if key in seen:
            continue
        seen.add(key)
        deduped.append((text, src))
    return deduped
