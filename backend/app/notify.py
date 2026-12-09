"""Alertas de handshake hacia todos tus dispositivos.

Dos canales complementarios para que funcione para todos:

* SMS al número real  -> cualquier teléfono (iPhone, Android, básico), sin internet.
* Web Push            -> la PWA en iPhone (iOS 16.4+), Android y computadoras,
                         aunque el panel esté cerrado.
"""

import json
import logging
import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import telephony
from .config import get_settings
from .firewall import resolve_handshake
from .models import Handshake, PushSubscription

log = logging.getLogger("nulldial.notify")

ACTION_BY_DIGIT = {"1": "allow_once", "2": "whitelist", "3": "block"}
ACTION_LABEL = {"allow_once": "permitido una vez", "whitelist": "agregado a whitelist", "block": "bloqueado"}
COMMAND = re.compile(r"^\s*([123])\s*[-:]?\s*([A-Za-z0-9]{6})\s*$")


@dataclass(frozen=True)
class HandshakeAlert:
    id: int
    code: str
    from_number: str
    channel: str
    alias_label: str


def snapshot(h: Handshake) -> HandshakeAlert:
    return HandshakeAlert(h.id, h.code, h.from_number, h.channel, h.alias.label)


def alert_text(a: HandshakeAlert) -> str:
    # Sin emojis a propósito: un emoji pasa el SMS a UCS-2 (70 caracteres por parte)
    # y lo vuelve más caro y más largo en teléfonos básicos.
    what = "quiere llamarte" if a.channel == "call" else "te envio un SMS"
    return (
        f"[NullDial] {a.from_number} {what} en tu alias '{a.alias_label}'.\n"
        f"Responde:\n1 {a.code} = permitir una vez\n2 {a.code} = whitelist\n3 {a.code} = bloquear"
    )


def send_alerts(db: Session, a: HandshakeAlert) -> None:
    s = get_settings()
    if s.sms_alerts and s.control_number and s.real_phone_number:
        try:
            telephony.send_sms(s.real_phone_number, s.control_number, alert_text(a))
        except Exception:
            log.exception("no se pudo enviar la alerta por SMS")
    send_push(
        db,
        {
            "title": "Nox vio a alguien en la puerta",
            "body": f"{a.from_number} -> {a.alias_label} ({'llamada' if a.channel == 'call' else 'SMS'})",
            "tag": f"handshake-{a.id}",
            "url": "/",
        },
    )


def send_push(db: Session, payload: dict) -> int:
    s = get_settings()
    if not (s.vapid_public_key and s.vapid_private_key):
        return 0
    from pywebpush import WebPushException, webpush  # import perezoso: es opcional

    sent = 0
    for sub in db.scalars(select(PushSubscription)).all():
        try:
            webpush(
                subscription_info={"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
                data=json.dumps(payload),
                vapid_private_key=s.vapid_private_key,
                vapid_claims={"sub": s.vapid_subject},
                ttl=300,
            )
            sent += 1
        except WebPushException as e:
            status = getattr(e.response, "status_code", None)
            if status in (404, 410):  # el dispositivo se dio de baja: limpiar
                db.delete(sub)
            else:
                log.warning("push falló (%s): %s", status, e)
    db.commit()
    return sent


def handle_sms_command(db: Session, from_number: str, body: str) -> tuple[str | None, Handshake | None]:
    """Procesa '1 CODIGO' / '2 CODIGO' / '3 CODIGO' enviado al número de control.

    Devuelve (texto de respuesta, handshake resuelto). Un remitente que no es tu
    número real no recibe respuesta alguna: el número de control no se delata.
    """
    s = get_settings()
    if not s.real_phone_number or from_number != s.real_phone_number:
        log.warning("comando SMS ignorado: remitente no autorizado %s", from_number)
        return None, None

    m = COMMAND.match(body or "")
    if not m:
        return "[NullDial] Formato: 1 CODIGO (permitir), 2 CODIGO (whitelist), 3 CODIGO (bloquear).", None

    action = ACTION_BY_DIGIT[m.group(1)]
    code = m.group(2).upper()
    h = db.scalar(select(Handshake).where(Handshake.code == code, Handshake.status == "pending"))
    if h is None:
        return f"[NullDial] No hay ningun intento pendiente con el codigo {code}.", None

    resolve_handshake(db, h, action)
    return f"[NullDial] Listo: {h.from_number} {ACTION_LABEL[action]}.", h
