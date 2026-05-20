Write-Host "Setting up AI Joe..."
Push-Location "$PSScriptRoot\..\backend"
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
Pop-Location
Push-Location "$PSScriptRoot\..\frontend"
npm install
Pop-Location
Write-Host "Done. Copy .env.example to .env and set keys."
