<p align="center"><img src="frontend/public/icon-192.png" width="120" alt="Nox, el murciélago guardián de NullDial"></p>

# NullDial — Zero-Trust Telephony & Identity Firewall

Tu número real jamás sale de tu círculo de confianza. El mundo solo ve **alias desechables**, y cada intento de contacto pasa por un firewall de confianza cero antes de que suene tu teléfono.

> Concepto completo: [docs/CONCEPTO.md](docs/CONCEPTO.md)

## Para todos: iPhone, Android y cualquier teléfono

NullDial protege **a nivel de la red telefónica**, no dentro del teléfono. Por eso protege cualquier teléfono sin instalar nada: el filtro ocurre antes de que la llamada o el SMS lleguen a tu dispositivo.

Para **decidir** (permitir, whitelist o bloquear) hay tres canales, y puedes usar todos a la vez:

| Dispositivo | Protección | Alertas | Cómo apruebas |
|---|---|---|---|
| iPhone / iPad (iOS 16.4+) | ✅ | Push (instalando la PWA en la pantalla de inicio) y SMS | Panel o respuesta por SMS |
| Android | ✅ | Push (en Chrome o instalada) y SMS | Panel o respuesta por SMS |
| Teléfono básico, sin internet | ✅ | SMS | Respondes `1 CÓDIGO`, `2 CÓDIGO` o `3 CÓDIGO` |
| Computadora (Windows, macOS, Linux) | — | Push en el navegador | Panel |

**Aprobación por SMS.** Por cada intento nuevo, NullDial te manda desde tu *número de control*:

```
[NullDial] +528122222222 quiere llamarte en tu alias 'Entregas'.
Responde:
1 K7QPXM = permitir una vez
2 K7QPXM = whitelist
3 K7QPXM = bloquear
```

El código cambia en cada intento y es de un solo uso. Aunque alguien falsifique tu número, sin el código no puede aprobar nada. Los mensajes van sin emojis a propósito, para que sean baratos y se lean bien hasta en un teléfono básico.

## Nox, el guardián

<img src="frontend/public/icon-192.png" width="64" align="left" alt="Nox">

**Nox** es el murciélago guardián de NullDial: gruñón con los extraños, tierno con los suyos y con un escudo con cerradura en el pecho.

¿Por qué un murciélago? Porque "escucha" con ecolocalización y detecta una amenaza antes de que llegue, que es justo lo que NullDial hace con cada llamada y SMS. Además, de día se esconde y de noche vigila, igual que tu número real. *Nox* significa "noche" en latín.

En el panel, Nox muestra el estado del sistema de un vistazo:

| Estado | Cómo se ve | Cuándo |
|---|---|---|
| **Vigilando** | Cejas rojas y cara de pocos amigos; respira y parpadea | Todo en orden |
| **Satisfecho** | Ojos cerrados y sonrisita, da un saltito | Login y listas vacías |
| **Asustado** | Ojos enormes, tiembla, aletea y suda | Alguien está tocando la puerta |
| **Dormido** | Colgado de cabeza en una rama, meciéndose | Sin conexión con el servidor |

Paleta *Medianoche*: negro, rojo y blanco. Si tu sistema pide menos animación (`prefers-reduced-motion`), Nox se queda quieto.

<br clear="left">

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
| Alertas universales | ✅ Web Push (iPhone, Android, computadora) y SMS con aprobación por código (cualquier teléfono) |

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
6. (Recomendado) Compra **un número más** para usarlo como `CONTROL_NUMBER` y apunta su webhook de SMS a la misma URL `/webhooks/twilio/sms`. Por ahí te llegan las alertas y respondes.

## Activar las notificaciones push

```bash
python backend/scripts/gen_vapid.py   # copia las dos líneas a .env
```

Luego abre el panel en cada dispositivo y presiona **Activar alertas aquí**.

- **iPhone/iPad:** primero *Compartir → Agregar a pantalla de inicio* y abre NullDial desde ese ícono. Apple solo permite push en apps web instaladas, desde iOS 16.4.
- **Android y computadoras:** funciona directo en el navegador.

Push requiere HTTPS. En local funciona con `localhost`; para tu teléfono usa tu dominio o un túnel (ngrok, Cloudflare Tunnel).

Sin credenciales, el backend corre en **modo simulado**: los SMS salientes solo se escriben en el log.

## Probar sin teléfono

```bash
curl -X POST localhost:8000/webhooks/twilio/voice -d "From=+528122222222" -d "To=<tu alias>"
```

(con `VALIDATE_TWILIO_SIGNATURE=false`). El intento aparece al instante en la pestaña **Handshakes**.

## Modelo de amenazas

| Amenaza | Defensa en NullDial |
|---|---|
| Tu número aparece en una filtración | Nunca lo diste: solo circulan alias. Sabes qué alias se filtró y lo quemas. |
| Bots y spam que prueban números | Todo número desconocido termina en handshake. Nada pasa por defecto. |
| Alguien finge ser Twilio y llama a tus webhooks | Se valida la firma `X-Twilio-Signature` en cada petición. |
| Alguien falsifica tu número para aprobarse por SMS | Hace falta el código de un solo uso de ese intento. Los remitentes ajenos no reciben respuesta. |
| Enumeración: "¿este número existe?" | Bloqueados y pendientes no reciben ninguna señal distinta. El número de control rechaza llamadas. |
| Robo del panel | La API exige token, y el token del WebSocket se valida igual. |

## Seguridad

- El panel y la API exigen `Authorization: Bearer <ADMIN_TOKEN>`. El WebSocket usa `?token=`.
- Los webhooks solo aceptan peticiones con firma válida de Twilio.
- Un remitente bloqueado o en espera no recibe ninguna respuesta que revele si el alias existe.
- `.env` nunca se sube al repo.

## Próximos pasos

- [x] Alertas de handshake por SMS (cualquier teléfono) y Web Push (iPhone, Android, computadora)
- [ ] Botones "Permitir / Bloquear" directo en la notificación push (Android y escritorio)
- [ ] Panel en inglés además de español
- [ ] Aprovisionar y liberar números de Twilio desde el panel
- [ ] Migraciones con Alembic
- [ ] Autenticación del panel con passkeys (WebAuthn) en lugar de token
- [ ] Detección de patrones (ráfagas, mismo número probando varios alias)
- [ ] CI con GitHub Actions (pytest + build del panel)
