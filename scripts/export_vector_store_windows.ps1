param(
  [Parameter(Mandatory=$true)] [string]$VectorStoreId
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$backendPython = '.\backend\.venv\Scripts\python.exe'
if (-not (Test-Path $backendPython)) {
  throw 'Backend venv missing. Run .\scripts\install_windows.ps1 first.'
}
if (-not $env:OPENAI_API_KEY) {
  throw 'OPENAI_API_KEY is not set in your environment. Set it temporarily before running this script.'
}

& $backendPython .\scripts\export_openai_vector_store.py --vector-store-id $VectorStoreId
& $backendPython -c "import sys; from pathlib import Path; sys.path.insert(0, str(Path('backend').resolve())); from app.tools import ingest_knowledge_folder; from app.config import settings; files, chunks = ingest_knowledge_folder(str(settings.export_dir_path / 'raw')); print({'ingested_files': len(files), 'chunks': chunks})"
