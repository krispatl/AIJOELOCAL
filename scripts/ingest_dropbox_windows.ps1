$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$backendPython = '.\backend\.venv\Scripts\python.exe'
$dropboxPath = Join-Path $Root 'backend\data\knowledge\dropbox'

if (-not (Test-Path $backendPython)) {
  throw 'Backend venv missing. Run .\scripts\install_windows.ps1 first.'
}

if (-not (Test-Path $dropboxPath)) {
  New-Item -ItemType Directory -Path $dropboxPath | Out-Null
}

Write-Host "Ingesting from: $dropboxPath"
& $backendPython -c "import sys; from pathlib import Path; sys.path.insert(0, str(Path('backend').resolve())); from app.tools import ingest_knowledge_folder; files, chunks = ingest_knowledge_folder(r'backend/data/knowledge/dropbox'); print({'ingested_files': files, 'chunks': chunks})"
