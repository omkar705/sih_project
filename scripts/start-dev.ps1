# PowerShell Script to Start the Bitcoin Investigative Intelligence Platform Docker Compose Stack

Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "Starting Bitcoin Investigative Intelligence Platform..." -ForegroundColor Cyan
Write-Host "Services: btc-intel-postgres (5434), btc-intel-backend (8001), btc-intel-frontend (3001)" -ForegroundColor Yellow
Write-Host "==================================================================" -ForegroundColor Cyan

# Check for .env file
if (-not (Test-Path ".env")) {
    Write-Host "Creating .env from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
}

# Run docker compose
docker compose up -d --build

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "Stack successfully started!" -ForegroundColor Green
    Write-Host "Frontend: http://localhost:3001" -ForegroundColor White
    Write-Host "Backend:  http://localhost:8001/api/v1/health" -ForegroundColor White
    Write-Host "API Docs: http://localhost:8001/docs" -ForegroundColor White
} else {
    Write-Host "Error starting Docker stack. Check logs above." -ForegroundColor Red
}
