#!/usr/bin/env bash
# NullDial: prepara todo para desarrollo local en macOS / Linux.
#   ./scripts/setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."

echo -e "\n  NullDial - preparando tu entorno\n"
[ -d .venv ] || python3 -m venv .venv
PY=.venv/bin/python
echo "-> Instalando dependencias del backend"
$PY -m pip install --upgrade pip --quiet
$PY -m pip install -r backend/requirements-dev.txt --quiet

if [ ! -f .env ]; then
  TOKEN=$($PY -c "import secrets; print(secrets.token_urlsafe(24))")
  sed -e "s|^ADMIN_TOKEN=.*|ADMIN_TOKEN=$TOKEN|" \
      -e "s|^VALIDATE_TWILIO_SIGNATURE=.*|VALIDATE_TWILIO_SIGNATURE=false|" \
      -e "s|^REAL_PHONE_NUMBER=.*|REAL_PHONE_NUMBER=+528100000000|" \
      -e "s|^CONTROL_NUMBER=.*|CONTROL_NUMBER=+528199999999|" .env.example > .env
  printf '\n# Desarrollo local sin Docker (Docker Compose ignora esta linea y usa Postgres)\nDATABASE_URL=sqlite:///./nulldial-dev.db\n' >> .env
  echo "-> Cree .env. Tu token para entrar al panel es: $TOKEN"
else
  echo "-> .env ya existe, no lo toco"
fi

if command -v npm >/dev/null; then (cd frontend && npm install --silent); else echo "-> Node no esta instalado: el panel se salta (https://nodejs.org)"; fi

echo -e "\nListo. Siguientes pasos:\n  source .venv/bin/activate\n  cd backend && uvicorn app.main:app --reload\n  pytest\n"
