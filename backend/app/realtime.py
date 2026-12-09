"""Canal en tiempo real (WebSocket) hacia el panel para los handshakes."""

import json
import logging

import anyio
from fastapi import WebSocket

log = logging.getLogger("nulldial.realtime")


class ConnectionManager:
    def __init__(self) -> None:
        self._clients: set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._clients.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self._clients.discard(ws)

    async def broadcast(self, event: str, data: dict) -> None:
        message = json.dumps({"event": event, "data": data}, default=str)
        for ws in list(self._clients):
            try:
                await ws.send_text(message)
            except Exception:  # cliente caído
                self.disconnect(ws)

    def broadcast_from_thread(self, event: str, data: dict) -> None:
        """Para endpoints síncronos (corren en el threadpool de FastAPI)."""
        try:
            anyio.from_thread.run(self.broadcast, event, data)
        except RuntimeError:
            log.debug("sin event loop disponible; evento %s no enviado", event)


manager = ConnectionManager()
