# Clear Python cache and restart fresh
Write-Host "Clearing Python cache..." -ForegroundColor Yellow

# Remove __pycache__ directories
Get-ChildItem -Path . -Recurse -Directory -Filter "__pycache__" | ForEach-Object {
    Write-Host "  Removing: $($_.FullName)" -ForegroundColor Gray
    Remove-Item $_.FullName -Recurse -Force
}

# Remove .pyc files
Get-ChildItem -Path . -Recurse -Filter "*.pyc" | ForEach-Object {
    Write-Host "  Removing: $($_.FullName)" -ForegroundColor Gray
    Remove-Item $_.FullName -Force
}

# Remove .pyo files
Get-ChildItem -Path . -Recurse -Filter "*.pyo" | ForEach-Object {
    Write-Host "  Removing: $($_.FullName)" -ForegroundColor Gray
    Remove-Item $_.FullName -Force
}

Write-Host ""
Write-Host "Cache cleared!" -ForegroundColor Green
Write-Host ""
Write-Host "Now restart the server with:" -ForegroundColor Cyan
Write-Host "  python server.py" -ForegroundColor White
Write-Host ""
Write-Host "And hard refresh the browser with Ctrl+Shift+R" -ForegroundColor Cyan

