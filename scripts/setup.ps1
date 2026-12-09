# NullDial: prepara todo para desarrollo local en Windows.
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host ""
Write-Host "  NullDial - preparando tu entorno" -ForegroundColor Red
Write-Host ""

# 1. Entorno virtual en .venv (VS Code lo detecta y lo activa solo)
if (-not (Test-Path ".venv")) {
    Write-Host "-> Creando entorno virtual .venv"
    if (Get-Command py -ErrorAction SilentlyContinue) { py -3 -m venv .venv } else { python -m venv .venv }
}
$py = Join-Path $root ".venv\Scripts\python.exe"

Write-Host "-> Instalando dependencias del backend (la primera vez tarda un poco)"
& $py -m pip install --upgrade pip --quiet
& $py -m pip install -r backend\requirements-dev.txt --quiet

# 2. .env para desarrollo local (SQLite, sin Twilio, token generado)
if (-not (Test-Path ".env")) {
    $token = & $py -c "import secrets; print(secrets.token_urlsafe(24))"
    $lines = Get-Content ".env.example" -Encoding UTF8 | ForEach-Object {
        $_ -replace '^ADMIN_TOKEN=.*', "ADMIN_TOKEN=$token" `
           -replace '^VALIDATE_TWILIO_SIGNATURE=.*', 'VALIDATE_TWILIO_SIGNATURE=false' `
           -replace '^REAL_PHONE_NUMBER=.*', 'REAL_PHONE_NUMBER=+528100000000' `
           -replace '^CONTROL_NUMBER=.*', 'CONTROL_NUMBER=+528199999999'
    }
    $lines += ""
    $lines += "# Desarrollo local sin Docker (Docker Compose ignora esta linea y usa Postgres)"
    $lines += "DATABASE_URL=sqlite:///./nulldial-dev.db"
    [System.IO.File]::WriteAllLines((Join-Path $root ".env"), $lines)
    Write-Host "-> Cree .env. Tu token para entrar al panel es:" -NoNewline
    Write-Host " $token" -ForegroundColor Yellow
} else {
    Write-Host "-> .env ya existe, no lo toco"
}

# 3. Panel (solo si hay Node)
if (Get-Command npm -ErrorAction SilentlyContinue) {
    Write-Host "-> Instalando dependencias del panel"
    Push-Location frontend; npm install --silent; Pop-Location
} else {
    Write-Host "-> Node no esta instalado: el panel se salta. Instalalo con:" -NoNewline
    Write-Host " winget install OpenJS.NodeJS.LTS" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Listo. Siguientes pasos:" -ForegroundColor Green
Write-Host "  scripts\dev.ps1          levanta backend (+ panel si hay Node)"
Write-Host "  scripts\test.ps1         corre las pruebas"
Write-Host "  .venv\Scripts\python backend\scripts\simulate.py demo   simula una llamada"
Write-Host ""
