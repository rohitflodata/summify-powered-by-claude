# Build standalone Windows executable for Summify - Powered By Claude
# Usage: .\build_exe.ps1

$ErrorActionPreference = "Stop"

Write-Host "Building Summify.exe..." -ForegroundColor Cyan

uv run pyinstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name "Summify" `
    --icon "assets/icon.ico" `
    --add-data "assets;assets" `
    --collect-all "claude_agent_sdk" `
    --collect-all "flet" `
    --collect-all "flet_desktop" `
    --collect-all "docx" `
    app.py

Write-Host "`nBuild complete: dist\Summify.exe" -ForegroundColor Green
