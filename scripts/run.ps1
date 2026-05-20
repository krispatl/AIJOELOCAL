Start-Process powershell -ArgumentList '-NoExit','-Command','cd "$PSScriptRoot\..\backend"; .\.venv\Scripts\activate; uvicorn app.main:app --reload --port 8000'
Start-Process powershell -ArgumentList '-NoExit','-Command','cd "$PSScriptRoot\..\frontend"; npm run dev'
