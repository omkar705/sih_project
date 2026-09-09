# PowerShell Script to Start the SIH Platform Docker Compose Stack

Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "Starting SIH Bitcoin Intelligence Platform (Phase 0 Foundation)..." -ForegroundColor Cyan
Write-Host "Services: sih-postgres (5434), sih-backend (8001), sih-frontend (3001)" -ForegroundColor Yellow
Write-Host "Existing DeepPrep services (3000, 8000, 5433) are preserved." -ForegroundColor Yellow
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
