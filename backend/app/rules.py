"""Motor de reglas Zero Trust de NullDial.

Funciones puras, sin base de datos ni red, para que cada decisión sea fácil de
probar. El orden de evaluación es deliberado: las reglas del alias son duras
(aplican a todos), después las del contacto, y lo que no esté autorizado de
forma explícita termina en un handshake (nunca se deja pasar por defecto).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timezone
from enum import StrEnum


class Channel(StrEnum):
    CALL = "call"
    SMS = "sms"


class Verdict(StrEnum):
    ALLOW = "allow"          # se reenvía a tu número real
    BLOCK = "block"          # se rechaza y se registra
    HANDSHAKE = "handshake"  # se retiene y se pide tu aprobación


class ContactAction(StrEnum):
    WHITELIST = "whitelist"
    BLACKLIST = "blacklist"


@dataclass(frozen=True)
class AliasPolicy:
    active: bool
    allow_calls: bool = True
    allow_sms: bool = True
    window_start: time | None = None
    window_end: time | None = None
    expires_at: datetime | None = None


@dataclass(frozen=True)
class ContactPolicy:
    action: ContactAction
    allow_calls: bool = True
    allow_sms: bool = True
    window_start: time | None = None
    window_end: time | None = None


@dataclass(frozen=True)
class Decision:
    verdict: Verdict
    reason: str


def as_utc(dt: datetime) -> datetime:
    """SQLite devuelve fechas sin zona; las tratamos como UTC."""
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def in_window(now: time, start: time | None, end: time | None) -> bool:
    """True si `now` cae en [start, end). Soporta ventanas que cruzan medianoche."""
    if start is None or end is None:
        return True
    if start <= end:
        return start <= now < end
    return now >= start or now < end


def channel_allowed(channel: Channel, allow_calls: bool, allow_sms: bool) -> bool:
    return allow_calls if channel is Channel.CALL else allow_sms


def evaluate(
    alias: AliasPolicy | None,
    contact: ContactPolicy | None,
    channel: Channel,
    now_utc: datetime,
    local_time: time,
    has_one_time_pass: bool = False,
) -> Decision:
    """Decide qué hacer con un intento de contacto entrante."""
    if alias is None:
        return Decision(Verdict.BLOCK, "alias inexistente")
    if not alias.active:
        return Decision(Verdict.BLOCK, "alias quemado (kill switch)")
    if alias.expires_at is not None and as_utc(alias.expires_at) <= now_utc:
        return Decision(Verdict.BLOCK, "alias expirado")
    if not channel_allowed(channel, alias.allow_calls, alias.allow_sms):
        return Decision(Verdict.BLOCK, f"el alias no acepta {channel.value}")
    if not in_window(local_time, alias.window_start, alias.window_end):
        return Decision(Verdict.BLOCK, "fuera de la ventana horaria del alias")

    if contact is not None:
        if contact.action is ContactAction.BLACKLIST:
            return Decision(Verdict.BLOCK, "número en blacklist")
        if not channel_allowed(channel, contact.allow_calls, contact.allow_sms):
            return Decision(Verdict.BLOCK, f"el contacto no tiene permiso de {channel.value}")
        if not in_window(local_time, contact.window_start, contact.window_end):
            return Decision(Verdict.BLOCK, "fuera de la ventana horaria del contacto")
        return Decision(Verdict.ALLOW, "número en whitelist")

    if has_one_time_pass:
        return Decision(Verdict.ALLOW, "permitido una vez (handshake aprobado)")

    return Decision(Verdict.HANDSHAKE, "número desconocido: requiere aprobación")
