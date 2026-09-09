# PowerShell Script to Stop the SIH Platform Docker Compose Stack

Write-Host "Stopping SIH Bitcoin Intelligence Platform..." -ForegroundColor Cyan

docker compose down

if ($LASTEXITCODE -eq 0) {
    Write-Host "Stack cleanly stopped. Database volume preserved." -ForegroundColor Green
} else {
    Write-Host "Error stopping Docker stack." -ForegroundColor Red
}
