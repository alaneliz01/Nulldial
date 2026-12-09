"""Webhooks que Twilio llama ante cada llamada o SMS entrante.

* A un alias          -> pasa por el firewall Zero Trust.
* Al número de control -> son tus respuestas "1/2/3 CÓDIGO" a una alerta.
"""

from fastapi import APIRouter, HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool
from twilio.twiml.messaging_response import MessagingResponse
from twilio.twiml.voice_response import VoiceResponse

from .. import notify, telephony
from ..config import get_settings
from ..db import SessionLocal
from ..firewall import InboundResult, forward_text, process_inbound
from ..realtime import manager
from ..rules import Channel, Verdict
from ..schemas import HandshakeOut

router = APIRouter(prefix="/webhooks/twilio", tags=["webhooks"])

XML = "application/xml"


async def _verified_form(request: Request) -> dict[str, str]:
    form = {k: str(v) for k, v in (await request.form()).items()}
    url = get_settings().public_base_url.rstrip("/") + request.url.path
    if not telephony.signature_is_valid(url, form, request.headers.get("X-Twilio-Signature", "")):
        raise HTTPException(403, "firma de Twilio inválida")
    return form


def _is_control(number: str) -> bool:
    control = get_settings().control_number
    return bool(control) and number == control


def _run(alias_number: str, from_number: str, channel: Channel, body: str | None) -> tuple[InboundResult, dict | None]:
    with SessionLocal() as db:
        result = process_inbound(db, alias_number, from_number, channel, body)
        payload = None
        if result.handshake is not None:
            payload = HandshakeOut.model_validate(result.handshake).model_dump()
            if result.new_handshake:
                notify.send_alerts(db, notify.snapshot(result.handshake))
        return result, payload


async def _notify_panel(result: InboundResult, payload: dict | None) -> None:
    if payload is not None:
        await manager.broadcast("handshake.new", payload)
    await manager.broadcast("contact.attempt", {"verdict": result.decision.verdict, "reason": result.decision.reason})


@router.post("/voice")
async def voice(request: Request) -> Response:
    form = await _verified_form(request)
    twiml = VoiceResponse()
    if _is_control(form.get("To", "")):
        twiml.reject(reason="busy")  # el número de control solo habla por SMS
        return Response(str(twiml), media_type=XML)

    result, payload = await run_in_threadpool(_run, form.get("To", ""), form.get("From", ""), Channel.CALL, None)
    await _notify_panel(result, payload)

    verdict = result.decision.verdict
    if verdict is Verdict.ALLOW:
        # El llamante ve el alias, nunca tu número real.
        dial = twiml.dial(caller_id=form.get("To"))
        dial.number(get_settings().real_phone_number)
    elif verdict is Verdict.HANDSHAKE:
        twiml.say(
            "Este número requiere verificación. Tu solicitud fue enviada. Intenta de nuevo en unos minutos.",
            language="es-MX",
        )
        twiml.hangup()
    else:
        twiml.reject(reason="busy")
    return Response(str(twiml), media_type=XML)


def _control_command(from_number: str, body: str) -> tuple[str | None, dict | None]:
    with SessionLocal() as db:
        reply, h = notify.handle_sms_command(db, from_number, body)
        return reply, (HandshakeOut.model_validate(h).model_dump() if h is not None else None)


@router.post("/sms")
async def sms(request: Request) -> Response:
    form = await _verified_form(request)
    body = form.get("Body", "")
    twiml = MessagingResponse()

    if _is_control(form.get("To", "")):
        reply, resolved = await run_in_threadpool(_control_command, form.get("From", ""), body)
        if resolved is not None:
            await manager.broadcast("handshake.resolved", resolved)
        if reply:
            twiml.message(reply)
        return Response(str(twiml), media_type=XML)

    result, payload = await run_in_threadpool(_run, form.get("To", ""), form.get("From", ""), Channel.SMS, body)
    await _notify_panel(result, payload)

    if result.decision.verdict is Verdict.ALLOW and result.alias is not None:
        twiml.message(forward_text(result.alias, form.get("From", ""), body), to=get_settings().real_phone_number)
    # BLOCK y HANDSHAKE: silencio total. El remitente no aprende nada.
    return Response(str(twiml), media_type=XML)
