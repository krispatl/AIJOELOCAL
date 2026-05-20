#!/usr/bin/env python3
"""
Download files from an OpenAI Vector Store into AI Joe's local knowledge folder,
and optionally ingest them into the local Chroma DB used by the agent.

Usage:
  python scripts/sync_openai_vector_store.py --vector-store-id vs_123 --ingest

Reads OPENAI_API_KEY from AI Joe root .env (or environment).
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv
from openai import OpenAI, BadRequestError


def sanitize_filename(name: str) -> str:
    name = (name or "file").strip()
    name = re.sub(r"[^a-zA-Z0-9._-]+", "_", name)
    return name[:180] or "file"


def ensure_unique(path: Path) -> Path:
    if not path.exists():
        return path
    stem, suffix = path.stem, path.suffix
    i = 2
    while True:
        candidate = path.with_name(f"{stem}_{i}{suffix}")
        if not candidate.exists():
            return candidate
        i += 1


def download_vector_store_files(client: OpenAI, vector_store_id: str, out_dir: Path) -> tuple[list[Path], list[dict]]:
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Listing files in vector store: {vector_store_id}")
    # Support SDK variants: newer clients expose either .vector_stores or .beta.vector_stores
    vs_api = getattr(client, 'vector_stores', None)
    if vs_api is None and hasattr(client, 'beta'):
        vs_api = getattr(client.beta, 'vector_stores', None)
    if vs_api is None:
        raise RuntimeError('This openai SDK build does not expose vector_stores API. Please upgrade openai package.')

    items = vs_api.files.list(vector_store_id=vector_store_id, limit=100)

    saved: list[Path] = []
    manifest: list[dict] = []
    total = 0
    while True:
        for item in items.data:
            total += 1
            file_id = item.id
            file_obj = client.files.retrieve(file_id)
            filename = sanitize_filename(getattr(file_obj, "filename", None) or f"{file_id}.txt")
            target = ensure_unique(out_dir / filename)

            row = {"file_id": file_id, "filename": filename, "purpose": getattr(file_obj, "purpose", None)}
            manifest.append(row)

            try:
                content_resp = client.files.content(file_id)
                data = content_resp.read() if hasattr(content_resp, "read") else bytes(content_resp)
                target.write_bytes(data)
                saved.append(target)
                print(f"  [{total}] saved: {target.name}")
            except BadRequestError as e:
                print(f"  [{total}] skipped download ({filename}): {e}")

        if not getattr(items, "has_next_page", lambda: False)():
            break
        items = items.get_next_page()

    return saved, manifest


def ingest_into_local_chroma(repo_root: Path, folder: Path):
    backend_root = repo_root / "backend"
    sys.path.insert(0, str(backend_root))

    from app.tools import ingest_knowledge_folder  # type: ignore

    files, chunks = ingest_knowledge_folder(str(folder))
    return files, chunks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vector-store-id", required=True, help="OpenAI Vector Store ID (e.g. vs_...)" )
    parser.add_argument("--ingest", action="store_true", help="Ingest downloaded files into local Chroma DB")
    parser.add_argument("--subdir", default="openai_imports", help="Subfolder under backend/data/knowledge")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    load_dotenv(repo_root / ".env")

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("OPENAI_API_KEY missing. Put it in AI Joe .env")

    knowledge_dir = repo_root / "backend" / "data" / "knowledge" / args.subdir
    knowledge_dir.mkdir(parents=True, exist_ok=True)

    client = OpenAI(api_key=api_key, base_url=os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1")

    print(f"Output knowledge folder: {knowledge_dir}")
    downloaded, manifest = download_vector_store_files(client, args.vector_store_id, knowledge_dir)
    print(f"Downloaded {len(downloaded)} file(s)")

    manifest_path = knowledge_dir / f"vector_store_manifest_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    manifest_path.write_text("\n".join([f"{m['file_id']}\t{m['filename']}\tpurpose={m.get('purpose')}" for m in manifest]), encoding='utf-8')
    print(f"Wrote manifest: {manifest_path}")

    if args.ingest:
        files, chunks = ingest_into_local_chroma(repo_root, knowledge_dir)
        print(f"Ingested into local Chroma: {len(files)} file(s), {chunks} chunks")

    print("Done.")


if __name__ == "__main__":
    main()
