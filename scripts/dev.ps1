# NullDial: levanta el backend (y el panel en otra ventana si hay Node).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { Write-Host "Primero corre scripts\setup.ps1" -ForegroundColor Yellow; exit 1 }

if (Get-Command npm -ErrorAction SilentlyContinue) {
    Start-Process powershell -WorkingDirectory (Join-Path $root "frontend") -ArgumentList "-NoExit", "-Command", "npm run dev"
    Write-Host "Panel:   http://localhost:5173" -ForegroundColor Green
} else {
    Write-Host "Sin Node: usa la API interactiva en http://localhost:8000/docs (boton Authorize con tu ADMIN_TOKEN)" -ForegroundColor Yellow
}
Write-Host "Backend: http://localhost:8000/docs" -ForegroundColor Green
Set-Location (Join-Path $root "backend")
& $py -m uvicorn app.main:app --reload --port 8000
