# NullDial: corre las pruebas del backend. Argumentos extra van a pytest (ej. -k sms).
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { Write-Host "Primero corre scripts\setup.ps1" -ForegroundColor Yellow; exit 1 }
Set-Location (Join-Path $root "backend")
& $py -m pytest @args
