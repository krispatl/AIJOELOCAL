from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\kris")
MANIFEST = Path(r"C:\Users\kris\Desktop\AI joe\backend\data\knowledge\openai_vector_store\manifest.json")
SEARCH_DIRS = [
    ROOT / "Desktop",
    ROOT / "Documents",
    ROOT / "Downloads",
    ROOT / "OneDrive",
]

manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
filenames = {item["filename"] for item in manifest.get("files", []) if item.get("filename")}
results = []

for base in SEARCH_DIRS:
    if not base.exists():
        continue
    for p in base.rglob("*"):
        if p.is_file() and p.name in filenames:
            results.append({
                "filename": p.name,
                "path": str(p),
                "bytes": p.stat().st_size,
            })

print(json.dumps(sorted(results, key=lambda x: (-x["bytes"], x["filename"])), indent=2))
