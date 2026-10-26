# Start ForgeMind AI backend
Set-Location "$PSScriptRoot\apps\api"
Write-Host "Starting ForgeMind AI API on http://localhost:8000" -ForegroundColor Cyan
Write-Host "API docs: http://localhost:8000/api/docs" -ForegroundColor Cyan
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
