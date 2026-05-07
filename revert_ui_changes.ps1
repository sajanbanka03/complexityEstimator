# BUSLA UI Revert Script
# Run this script to revert all UI changes to the original state
# Usage: .\revert_ui_changes.ps1

Write-Host "================================" -ForegroundColor Cyan
Write-Host "BUSLA UI Changes - Revert Script" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$backupDir = Join-Path $scriptDir "templates_backup"
$templatesDir = Join-Path $scriptDir "templates"

# Check if backup exists
if (-not (Test-Path "$backupDir\index.html.bak")) {
    Write-Host "ERROR: Backup file not found at $backupDir\index.html.bak" -ForegroundColor Red
    Write-Host "Cannot revert changes." -ForegroundColor Red
    exit 1
}

Write-Host "This will revert the following changes:" -ForegroundColor Yellow
Write-Host "  1. index.html - Restore original homepage" -ForegroundColor White
Write-Host "  2. single.html - Restore navigation" -ForegroundColor White
Write-Host "  3. initiative.html - Restore navigation & header" -ForegroundColor White
Write-Host "  4. login.html - Restore navigation" -ForegroundColor White
Write-Host "  5. upload.html - Restore navigation" -ForegroundColor White
Write-Host ""

$confirm = Read-Host "Are you sure you want to revert all UI changes? (Y/N)"

if ($confirm -ne 'Y' -and $confirm -ne 'y') {
    Write-Host "Revert cancelled." -ForegroundColor Yellow
    exit 0
}

Write-Host ""
Write-Host "Reverting files..." -ForegroundColor Green

# 1. Restore index.html from backup
try {
    Copy-Item -Path "$backupDir\index.html.bak" -Destination "$templatesDir\index.html" -Force
    Write-Host "  [OK] index.html restored" -ForegroundColor Green
} catch {
    Write-Host "  [FAIL] index.html - $_" -ForegroundColor Red
}

# 2. Revert single.html navigation
try {
    $content = Get-Content "$templatesDir\single.html" -Raw
    $content = $content -replace '<a class="nav-link active" href="/single">Estimate</a>\s*<a class="nav-link" href="/initiative">Bulk</a>\s*<a class="nav-link" href="/upload">Upload</a>\s*<a class="nav-link" href="/login"><i class="bi bi-gear"></i></a>', '<a class="nav-link active" href="/single">Estimate</a>
                <a class="nav-link" href="/initiative">Initiative</a>
                <a class="nav-link" href="/upload">Upload File</a>'
    Set-Content -Path "$templatesDir\single.html" -Value $content
    Write-Host "  [OK] single.html navigation restored" -ForegroundColor Green
} catch {
    Write-Host "  [FAIL] single.html - $_" -ForegroundColor Red
}

# 3. Revert initiative.html
try {
    $content = Get-Content "$templatesDir\initiative.html" -Raw
    $content = $content -replace '<a class="nav-link" href="/single">Estimate</a><a class="nav-link active" href="/initiative">Bulk</a><a class="nav-link" href="/upload">Upload</a><a class="nav-link" href="/login"><i class="bi bi-gear"></i></a>', '<a class="nav-link" href="/single">Single Ticket</a><a class="nav-link active" href="/initiative">Initiative</a>'
    $content = $content -replace 'Bulk Estimation</h5>', 'Initiative Details</h5>'
    Set-Content -Path "$templatesDir\initiative.html" -Value $content
    Write-Host "  [OK] initiative.html restored" -ForegroundColor Green
} catch {
    Write-Host "  [FAIL] initiative.html - $_" -ForegroundColor Red
}

# 4. Revert login.html navigation
try {
    $content = Get-Content "$templatesDir\login.html" -Raw
    $content = $content -replace '<a class="nav-link" href="/single">Estimate</a>\s*<a class="nav-link" href="/initiative">Bulk</a>\s*<a class="nav-link" href="/upload">Upload</a>\s*<a class="nav-link active" href="/login"><i class="bi bi-gear"></i></a>', '<a class="nav-link" href="/single">Single Ticket</a>
                <a class="nav-link" href="/initiative">Initiative</a>
                <a class="nav-link active" href="/login">JIRA Login</a>'
    Set-Content -Path "$templatesDir\login.html" -Value $content
    Write-Host "  [OK] login.html navigation restored" -ForegroundColor Green
} catch {
    Write-Host "  [FAIL] login.html - $_" -ForegroundColor Red
}

# 5. Revert upload.html navigation
try {
    $content = Get-Content "$templatesDir\upload.html" -Raw
    $content = $content -replace '<a class="nav-link" href="/single">Estimate</a>\s*<a class="nav-link" href="/initiative">Bulk</a>\s*<a class="nav-link active" href="/upload">Upload</a>\s*<a class="nav-link" href="/login"><i class="bi bi-gear"></i></a>', '<a class="nav-link" href="/single">Single Ticket</a>
                <a class="nav-link" href="/initiative">Initiative</a>
                <a class="nav-link active" href="/upload">Upload File</a>
                <a class="nav-link" href="/login">JIRA Login</a>'
    Set-Content -Path "$templatesDir\upload.html" -Value $content
    Write-Host "  [OK] upload.html navigation restored" -ForegroundColor Green
} catch {
    Write-Host "  [FAIL] upload.html - $_" -ForegroundColor Red
}

Write-Host ""
Write-Host "================================" -ForegroundColor Cyan
Write-Host "Revert complete!" -ForegroundColor Green
Write-Host "Please restart the server to see changes." -ForegroundColor Yellow
Write-Host "================================" -ForegroundColor Cyan

