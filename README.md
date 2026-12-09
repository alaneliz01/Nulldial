# NullDial — Zero-Trust Telephony & Identity Firewall

Tu número real jamás sale de tu círculo de confianza. El mundo solo ve **alias desechables**, y cada intento de contacto pasa por un firewall de confianza cero antes de que suene tu teléfono.

> Concepto completo: [docs/CONCEPTO.md](docs/CONCEPTO.md)

## Cómo funciona

```
Llamada / SMS ──► Twilio ──webhook──► Backend (FastAPI)
                                        │  motor de reglas Zero Trust
                                        ├─ ALLOW      ─► reenvía a tu número real (el llamante solo ve el alias)
                                        ├─ BLOCK      ─► rechaza en silencio y registra
                                        └─ HANDSHAKE  ─► retiene y avisa al panel por WebSocket
                                                          └─ tú decides: permitir una vez · whitelist · bloquear
```

**Orden de evaluación** ([backend/app/rules.py](backend/app/rules.py)). Lo que no está autorizado de forma explícita nunca pasa:

1. ¿El alias existe, está activo y no expiró? Si no → **BLOCK**
2. ¿El alias acepta este canal (llamada/SMS) y estamos dentro de su ventana horaria? Si no → **BLOCK**
3. ¿Hay una regla para el número (primero la del alias, luego la global)?
   - blacklist → **BLOCK**
   - whitelist (respetando su canal y su horario) → **ALLOW**
4. ¿Tiene un pase de "permitir una vez" vigente? → **ALLOW**, y el pase se consume
5. Cualquier otro caso → **HANDSHAKE**

## Funcionalidades del MVP

| Pilar | Estado |
|---|---|
| Alias contextuales por categoría | ✅ CRUD de alias con categoría, canales, ventana horaria y expiración |
| Handshake en tiempo real | ✅ WebSocket al panel + notificación del navegador; el SMS retenido se entrega al aprobar |
| Permisos granulares | ✅ Solo SMS / solo llamadas, ventana horaria (también nocturna), autodestrucción en N horas |
| Kill Switch | ✅ Quema el alias: rechaza todo, incluida la whitelist, y cierra los handshakes pendientes |
| Auditoría anti-OSINT | ✅ Bitácora completa, intentos por hora y números más bloqueados |

## Stack

| Capa | Tecnología |
|---|---|
| Pasarela telefónica | Twilio (webhooks de voz y SMS, validación de firma `X-Twilio-Signature`) |
| Backend | Python 3.13 · FastAPI · SQLAlchemy 2 |
| Base de datos | PostgreSQL 16 |
| Tiempo real | WebSockets |
| Panel | React + Vite + TypeScript, PWA en modo oscuro |
| Despliegue | Docker Compose |

## Arranque rápido (Docker)

```bash
cp .env.example .env        # llena ADMIN_TOKEN, POSTGRES_PASSWORD y REAL_PHONE_NUMBER
docker compose up --build
```

- Panel: http://localhost:8080 (entra con tu `ADMIN_TOKEN`)
- API y documentación interactiva: http://localhost:8000/docs

## Desarrollo local sin Docker

```bash
# Backend (usa SQLite para ir rápido)
cd backend
python -m venv .venv && .venv/Scripts/activate      # en macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
DATABASE_URL=sqlite:///./dev.db VALIDATE_TWILIO_SIGNATURE=false uvicorn app.main:app --reload
pytest

# Panel
cd frontend
npm install
npm run dev                  # http://localhost:5173, con proxy a :8000
```

## Conectar Twilio

1. Compra uno o más números en Twilio. Cada uno será un alias.
2. Regístralos en el panel, en la pestaña **Alias**.
3. Expón el backend con una URL pública, por ejemplo `ngrok http 8000`, y ponla en `PUBLIC_BASE_URL`.
4. En la configuración de cada número en Twilio:
   - *A call comes in* → `POST {PUBLIC_BASE_URL}/webhooks/twilio/voice`
   - *A message comes in* → `POST {PUBLIC_BASE_URL}/webhooks/twilio/sms`
5. Pon `TWILIO_ACCOUNT_SID` y `TWILIO_AUTH_TOKEN` en `.env`.

Sin credenciales, el backend corre en **modo simulado**: los SMS salientes solo se escriben en el log.

## Probar sin teléfono

```bash
curl -X POST localhost:8000/webhooks/twilio/voice -d "From=+528122222222" -d "To=<tu alias>"
```

(con `VALIDATE_TWILIO_SIGNATURE=false`). El intento aparece al instante en la pestaña **Handshakes**.

## Seguridad

- El panel y la API exigen `Authorization: Bearer <ADMIN_TOKEN>`. El WebSocket usa `?token=`.
- Los webhooks solo aceptan peticiones con firma válida de Twilio.
- Un remitente bloqueado o en espera no recibe ninguna respuesta que revele si el alias existe.
- `.env` nunca se sube al repo.

## Próximos pasos

- [ ] Alertas de handshake también por SMS o Telegram a tu teléfono
- [ ] Aprovisionar y liberar números de Twilio desde el panel
- [ ] Migraciones con Alembic
- [ ] Autenticación del panel con passkeys (WebAuthn) en lugar de token
- [ ] Detección de patrones (ráfagas, mismo número probando varios alias)
- [ ] CI con GitHub Actions (pytest + build del panel)
