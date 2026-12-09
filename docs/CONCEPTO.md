# Proyecto: NullDial (Zero-Trust Telephony & Identity Firewall)

El nombre lo dice todo: para el mundo exterior, tu número real es *null*. No existe, no se puede buscar, no se puede marcar. En lugar de que tu número sea una puerta abierta a tu vida digital, NullDial lo convierte en una fortaleza donde nadie entra, busca ni se comunica contigo sin pasar primero por tu autorización.

## El Concepto Central

Una plataforma de privacidad personal que actúa como un proxy inteligente (firewall) para tu línea telefónica. Tu número real jamás sale de tu círculo de confianza; el resto del mundo solo interactúa con identidades desechables (alias) controladas por reglas estrictas de Zero Trust (confianza cero).

## Funcionalidades Principales (Los Pilares de NullDial)

### Generación de Alias Contextuales
Creas números virtuales o tokens específicos por categoría (ej. Conocidos, Entregas, Redes Sociales, Trámites). Si un alias se filtra en una base de datos, sabes exactamente quién lo filtró.

### Handshake en Tiempo Real (Aprobación Previa)
Cuando un número desconocido intenta llamar o enviar un SMS a uno de tus alias, el sistema intercepta la petición antes de que suene tu teléfono y te manda una alerta inmediata:

> "[NullDial] El número +52 81 XXXX XXXX intenta contactar tu alias 'Conocidos'. ¿Permitir una vez, agregar a Whitelist o Bloquear?"

### Permisos Granulares
Puedes configurar reglas tipo firewall por cada contacto o alias:

- **Solo SMS** (ideal para códigos o paquetería).
- **Ventana de tiempo** (ej. permitir llamadas solo de 9:00 a 18:00).
- **Expiración automática** (el alias se autodestruye en 48 horas).

### Botón "Kill Switch" (Quemar Alias)
Con un solo clic revocas un alias comprometido. Para cualquier tercero o bot que lo tenga guardado, ese número simplemente deja de existir, mientras tu SIM real sigue intacta.

### Auditoría Anti-OSINT
Un dashboard que registra cada intento de contacto bloqueado, horarios y patrones, dándote visibilidad total de quién intenta rastrearte o contactarte sin permiso.

## Arquitectura Técnica Sugerida (Para llevarlo a código)

Puedes construir una prueba de concepto (MVP) completamente funcional y lista para portafolio con esta arquitectura:

| Capa | Tecnología sugerida | Rol en NullDial |
|---|---|---|
| Pasarela Telefónica | API de Twilio o Telnyx | Provee los números virtuales y redirige llamadas/SMS entrantes vía Webhooks hacia tu servidor. |
| Backend (El Motor) | ASP.NET Core Web API o Python (FastAPI) | Recibe el webhook, evalúa las reglas de la Whitelist y decide en milisegundos si redirige, rechaza o pide aprobación. |
| Base de Datos | PostgreSQL o SQL Server | Almacena Aliases, Whitelist, Reglas_Firewall y Logs_Bloqueos. |
| Tiempo Real | SignalR o WebSockets | Envía la notificación instantánea de "Handshake" a tu pantalla para aprobar o rechazar al vuelo. |
| Frontend / Panel | Angular o React (PWA en modo oscuro) | Tu centro de mando para crear alias, ver logs de intrusos y presionar el Kill Switch. |
| Despliegue | Docker Compose | Empaqueta la API, la base de datos y el frontend para correrlo en tu propio servidor o en la nube. |

## Por qué es un proyecto de nivel profesional

Aunque no puedas reescribir las redes celulares globales por tu cuenta, construir NullDial demuestra dominio real en arquitectura Zero Trust, manejo de webhooks en tiempo real, diseño de APIs seguras y defensa contra OSINT. Es el tipo de proyecto que destaca de inmediato en un portafolio de ciberseguridad o ingeniería de software porque resuelve un problema real que la industria todavía ignora.
