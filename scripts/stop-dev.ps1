# PowerShell Script to Stop the Bitcoin Investigative Intelligence Platform Docker Compose Stack

Write-Host "Stopping Bitcoin Investigative Intelligence Platform..." -ForegroundColor Cyan

docker compose down

if ($LASTEXITCODE -eq 0) {
    Write-Host "Stack cleanly stopped. Database volume preserved." -ForegroundColor Green
} else {
    Write-Host "Error stopping Docker stack." -ForegroundColor Red
}
