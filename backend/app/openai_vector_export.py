from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from openai import OpenAI

from .config import settings

logger = logging.getLogger("ai_joe.vector_export")


SAFE_CHARS = re.compile(r"[^A-Za-z0-9._-]+")


def _client(api_key: Optional[str] = None) -> OpenAI:
    kwargs = {"api_key": api_key or settings.OPENAI_API_KEY}
    if settings.OPENAI_BASE_URL:
        kwargs["base_url"] = settings.OPENAI_BASE_URL
    return OpenAI(**kwargs)


def _safe_name(name: str, fallback: str) -> str:
    cleaned = SAFE_CHARS.sub("_", (name or "").strip()).strip("._")
    return cleaned or fallback


def export_vector_store_files(
    vector_store_id: Optional[str] = None,
    output_dir: Optional[str] = None,
    api_key: Optional[str] = None,
) -> dict:
    vs_id = vector_store_id or settings.OPENAI_VECTOR_STORE_ID
    if not vs_id:
        raise ValueError("vector_store_id is required")
    if not (api_key or settings.OPENAI_API_KEY):
        raise ValueError("OPENAI_API_KEY is required")

    root = Path(output_dir) if output_dir else settings.export_dir_path
    raw_dir = root / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    client = _client(api_key=api_key)
    vs_api = getattr(client, "vector_stores", None)
    if vs_api is None and hasattr(client, "beta"):
        vs_api = getattr(client.beta, "vector_stores", None)
    if vs_api is None:
        raise RuntimeError("This OpenAI SDK build does not expose vector_stores APIs")

    items = []
    cursor = None
    while True:
        page = vs_api.files.list(vector_store_id=vs_id, after=cursor, limit=100)
        data = list(getattr(page, "data", []) or [])
        items.extend(data)
        if not getattr(page, "has_more", False) or not data:
            break
        cursor = data[-1].id

    downloaded: List[str] = []
    blocked: List[dict] = []
    manifest = {
        "vector_store_id": vs_id,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "file_count": len(items),
        "downloaded_count": 0,
        "blocked_count": 0,
        "files": [],
    }

    for item in items:
        vector_store_file_id = getattr(item, "id", None)
        source_file_id = getattr(item, "file_id", None) or vector_store_file_id
        if not source_file_id:
            continue
        meta = client.files.retrieve(source_file_id)
        filename = _safe_name(getattr(meta, "filename", None) or f"{source_file_id}.bin", f"{source_file_id}.bin")
        try:
            payload = client.files.content(source_file_id).read()
            out_path = raw_dir / filename
            if out_path.exists():
                stem = out_path.stem
                suffix = out_path.suffix
                out_path = raw_dir / f"{stem}_{source_file_id}{suffix}"
            out_path.write_bytes(payload)
            downloaded.append(str(out_path))
            manifest["files"].append(
                {
                    "vector_store_file_id": vector_store_file_id,
                    "source_file_id": source_file_id,
                    "filename": filename,
                    "bytes": len(payload),
                    "saved_to": str(out_path),
                    "status": "downloaded",
                }
            )
            logger.info("Downloaded vector-store file %s -> %s", source_file_id, out_path)
        except Exception as exc:
            row = {
                "vector_store_file_id": vector_store_file_id,
                "source_file_id": source_file_id,
                "filename": filename,
                "status": "blocked",
                "error": str(exc),
            }
            blocked.append(row)
            manifest["files"].append(row)
            logger.warning("Could not download %s: %s", source_file_id, exc)

    manifest["downloaded_count"] = len(downloaded)
    manifest["blocked_count"] = len(blocked)
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {
        "ok": True,
        "vector_store_id": vs_id,
        "output_dir": str(root),
        "file_count": len(items),
        "files": downloaded,
    }
