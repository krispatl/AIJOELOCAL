$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$backendPython = '.\backend\.venv\Scripts\python.exe'
if (-not (Test-Path $backendPython)) {
  throw 'Backend venv missing. Run .\scripts\install_windows.ps1 first.'
}

$backend = Start-Process -FilePath $backendPython -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000' -WorkingDirectory (Join-Path $Root 'backend') -PassThru
$frontend = Start-Process -FilePath 'npm' -ArgumentList 'run','dev','--','--host','127.0.0.1','--port','5173' -WorkingDirectory (Join-Path $Root 'frontend') -PassThru

Write-Host "Backend PID: $($backend.Id)"
Write-Host "Frontend PID: $($frontend.Id)"
Write-Host 'Open http://127.0.0.1:5173'
