"""Webhooks que Twilio llama ante cada llamada o SMS entrante a un alias."""

from fastapi import APIRouter, HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool
from twilio.twiml.messaging_response import MessagingResponse
from twilio.twiml.voice_response import VoiceResponse

from .. import telephony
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


def _run(alias_number: str, from_number: str, channel: Channel, body: str | None) -> InboundResult:
    with SessionLocal() as db:
        return process_inbound(db, alias_number, from_number, channel, body)


async def _notify(result: InboundResult) -> None:
    if result.handshake is not None:
        await manager.broadcast("handshake.new", HandshakeOut.model_validate(result.handshake).model_dump())
    await manager.broadcast("contact.attempt", {"verdict": result.decision.verdict, "reason": result.decision.reason})


@router.post("/voice")
async def voice(request: Request) -> Response:
    form = await _verified_form(request)
    result = await run_in_threadpool(_run, form.get("To", ""), form.get("From", ""), Channel.CALL, None)
    await _notify(result)

    twiml = VoiceResponse()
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


@router.post("/sms")
async def sms(request: Request) -> Response:
    form = await _verified_form(request)
    body = form.get("Body", "")
    result = await run_in_threadpool(_run, form.get("To", ""), form.get("From", ""), Channel.SMS, body)
    await _notify(result)

    twiml = MessagingResponse()
    if result.decision.verdict is Verdict.ALLOW and result.alias is not None:
        twiml.message(forward_text(result.alias, form.get("From", ""), body), to=get_settings().real_phone_number)
    # BLOCK y HANDSHAKE: silencio total. El remitente no aprende nada.
    return Response(str(twiml), media_type=XML)
