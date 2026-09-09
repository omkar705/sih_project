# PowerShell Script to Execute Platform Test Suite

Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "Running Phase 0 Foundation Tests..." -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan

# Test Backend via Python (if pytest is installed locally or inside docker)
if (Get-Command pytest -ErrorAction SilentlyContinue) {
    Write-Host "Running Backend Pytest Suite..." -ForegroundColor Yellow
    Push-Location backend
    pytest tests/ -v
    Pop-Location
} else {
    Write-Host "Local pytest not detected. If docker is running, running in container:" -ForegroundColor Yellow
    docker compose exec backend pytest tests/ -v
}

# Test Frontend Typecheck
if (Get-Command npm -ErrorAction SilentlyContinue) {
    Write-Host "Running Frontend Typecheck..." -ForegroundColor Yellow
    Push-Location frontend
    npm run typecheck
    Pop-Location
}
