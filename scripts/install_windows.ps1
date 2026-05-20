$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host '== AI Joe install (Windows) =='

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
  throw 'Python is required. Install Python 3.11+ first.'
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
  throw 'Node.js + npm are required. Install Node 20+ first.'
}
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
  throw 'Ollama is required. Install Ollama first: https://ollama.com/download'
}

Write-Host '== Backend venv =='
if (-not (Test-Path '.\backend\.venv\Scripts\python.exe')) {
  python -m venv .\backend\.venv
}

& .\backend\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\backend\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt

Write-Host '== Frontend deps =='
Push-Location .\frontend
npm install
Pop-Location

Write-Host '== Ollama embedding model =='
ollama pull nomic-embed-text

if (-not (Test-Path '.\.env') -and (Test-Path '.\.env.example')) {
  Copy-Item .\.env.example .\.env
  Write-Host 'Created .env from .env.example - fill in any missing values before production use.'
}

Write-Host 'Install complete.'
Write-Host 'Next:'
Write-Host '  1) Edit .env'
Write-Host '  2) Optional: export OpenAI vector store files'
Write-Host '  3) Run .\scripts\run_windows.ps1'
