from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

from app.openai_vector_export import export_vector_store_files  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Download all original files from an OpenAI vector store.")
    parser.add_argument("--vector-store-id", required=True, help="OpenAI vector store ID (vs_...).")
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "backend" / "data" / "knowledge" / "openai_vector_store"),
        help="Where downloaded originals + manifest.json should be saved.",
    )
    parser.add_argument(
        "--api-key",
        default=os.environ.get("OPENAI_API_KEY", ""),
        help="OpenAI API key. Prefer environment variable over shell history.",
    )
    args = parser.parse_args()

    result = export_vector_store_files(
        vector_store_id=args.vector_store_id,
        output_dir=args.output_dir,
        api_key=args.api_key or None,
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
