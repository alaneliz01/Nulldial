import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .db import init_db
from .realtime import manager
from .routers import api, webhooks
from .security import token_is_valid

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("nulldial")


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    if settings.admin_token == "change-me":
        log.warning("ADMIN_TOKEN usa el valor por defecto: cámbialo antes de exponer el servidor")
    if not settings.real_phone_number:
        log.warning("REAL_PHONE_NUMBER vacío: las llamadas permitidas no tendrán destino")
    init_db()
    yield


app = FastAPI(title="NullDial", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in get_settings().cors_origins.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(webhooks.router)
app.include_router(api.router)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.websocket("/ws")
async def ws(websocket: WebSocket, token: str = "") -> None:
    if not token_is_valid(token):
        await websocket.close(code=4401)
        return
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()  # mantener viva la conexión
    except WebSocketDisconnect:
        manager.disconnect(websocket)
