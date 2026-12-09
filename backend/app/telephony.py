"""Pasarela telefónica (Twilio). Sin credenciales corre en modo simulado."""

import logging

from twilio.request_validator import RequestValidator
from twilio.rest import Client

from .config import get_settings

log = logging.getLogger("nulldial.telephony")


def _client() -> Client | None:
    s = get_settings()
    if s.twilio_account_sid and s.twilio_auth_token:
        return Client(s.twilio_account_sid, s.twilio_auth_token)
    return None


def send_sms(to: str, from_: str, body: str) -> None:
    client = _client()
    if client is None:
        log.info("[dry-run] SMS %s -> %s: %s", from_, to, body)
        return
    client.messages.create(to=to, from_=from_, body=body)


def signature_is_valid(url: str, params: dict[str, str], signature: str) -> bool:
    s = get_settings()
    if not s.validate_twilio_signature:
        return True
    if not s.twilio_auth_token:
        log.warning("validate_twilio_signature activo pero sin TWILIO_AUTH_TOKEN")
        return False
    return RequestValidator(s.twilio_auth_token).validate(url, params, signature)
