"""Simulador de Twilio: prueba NullDial sin teléfono ni cuenta de Twilio.

Con el backend corriendo (scripts/dev.ps1 o la tarea "NullDial: backend"):

    python backend/scripts/simulate.py demo                  # crea un alias de prueba y simula una llamada desconocida
    python backend/scripts/simulate.py pending               # lista los intentos pendientes y sus códigos
    python backend/scripts/simulate.py reply "1 ABC234"      # respondes como si fuera desde tu teléfono
    python backend/scripts/simulate.py call +528122222222    # llamada de un número al alias de prueba
    python backend/scripts/simulate.py sms +528133333333 "Tu código es 1234"

Requiere VALIDATE_TWILIO_SIGNATURE=false en .env (el setup ya lo deja así).
"""

import argparse
import os
import re
import sys
from pathlib import Path

import httpx
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
ENV = {**dotenv_values(ROOT / ".env")}
BASE = "http://localhost:8000"
TOKEN = ENV.get("ADMIN_TOKEN", "")
REAL = ENV.get("REAL_PHONE_NUMBER") or "+528100000000"
CONTROL = ENV.get("CONTROL_NUMBER") or "+528199999999"
DEMO_ALIAS = "+528111111111"
STRANGER = "+528122222222"

if os.name == "nt":
    os.system("")  # activa colores ANSI en la consola de Windows

RED, GREEN, YELLOW, DIM, RESET = "\033[31m", "\033[32m", "\033[33m", "\033[2m", "\033[0m"


def api(method: str, path: str, **kw) -> httpx.Response:
    try:
        r = httpx.request(method, BASE + path, headers={"Authorization": f"Bearer {TOKEN}"}, timeout=10, **kw)
    except httpx.ConnectError:
        sys.exit(f"{RED}No hay backend en {BASE}. Levántalo con scripts\\dev.ps1 o la tarea 'NullDial: backend'.{RESET}")
    if r.status_code == 401:
        sys.exit(f"{RED}Token inválido: revisa ADMIN_TOKEN en .env{RESET}")
    if r.status_code == 403:
        sys.exit(f"{RED}Firma de Twilio rechazada: pon VALIDATE_TWILIO_SIGNATURE=false en .env para simular.{RESET}")
    return r


def explain(twiml: str) -> str:
    if "<Dial" in twiml:
        return f"{GREEN}PERMITIDA{RESET}: se reenvía a tu número real (el llamante solo ve el alias)"
    if "<Hangup" in twiml:
        return f"{YELLOW}HANDSHAKE{RESET}: Nox la retuvo y te pide aprobación"
    if "<Reject" in twiml:
        return f"{RED}BLOQUEADA{RESET}: rechazada en silencio"
    if "<Message" in twiml:
        msg = re.search(r"<Message[^>]*>(.*?)</Message>", twiml, re.S)
        return f"{GREEN}RESPUESTA SMS{RESET}: {msg.group(1) if msg else twiml}"
    return f"{DIM}sin respuesta (silencio){RESET}"


def ensure_demo_alias() -> None:
    aliases = api("GET", "/api/aliases").json()
    if not any(a["number"] == DEMO_ALIAS for a in aliases):
        api("POST", "/api/aliases", json={"label": "Demo", "category": "general", "number": DEMO_ALIAS})
        print(f"Creé el alias de prueba {DEMO_ALIAS} ('Demo')")


def call(from_: str, to: str) -> None:
    r = api("POST", "/webhooks/twilio/voice", data={"From": from_, "To": to})
    print(f"Llamada {from_} -> {to}: {explain(r.text)}")


def sms(from_: str, to: str, body: str) -> None:
    r = api("POST", "/webhooks/twilio/sms", data={"From": from_, "To": to, "Body": body})
    print(f"SMS {from_} -> {to}: {explain(r.text)}")


def pending() -> None:
    items = api("GET", "/api/handshakes").json()
    if not items:
        print("No hay intentos pendientes.")
    for h in items:
        kind = "llamada" if h["channel"] == "call" else "SMS"
        print(f"  #{h['id']}  {h['from_number']}  ({kind})  código {YELLOW}{h['code']}{RESET}")
    if items:
        code = items[0]["code"]
        print(f"\nAprueba como si fuera desde tu teléfono:  simulate.py reply \"1 {code}\"   (2 = whitelist, 3 = bloquear)")


def main() -> None:
    p = argparse.ArgumentParser(description="Simula llamadas y SMS de Twilio contra tu backend local.")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="crea un alias de prueba y simula una llamada desconocida")
    sub.add_parser("pending", help="lista intentos pendientes y sus códigos")
    c = sub.add_parser("call", help="simula una llamada")
    c.add_argument("from_", metavar="desde", nargs="?", default=STRANGER)
    c.add_argument("to", metavar="alias", nargs="?", default=DEMO_ALIAS)
    s = sub.add_parser("sms", help="simula un SMS")
    s.add_argument("from_", metavar="desde")
    s.add_argument("body", metavar="texto")
    s.add_argument("--to", default=DEMO_ALIAS)
    r = sub.add_parser("reply", help="responde a una alerta como si fuera desde tu teléfono")
    r.add_argument("body", metavar='"1 CODIGO"')
    a = p.parse_args()

    if a.cmd == "demo":
        ensure_demo_alias()
        call(STRANGER, DEMO_ALIAS)
        print()
        pending()
    elif a.cmd == "pending":
        pending()
    elif a.cmd == "call":
        call(a.from_, a.to)
    elif a.cmd == "sms":
        sms(a.from_, a.to, a.body)
    elif a.cmd == "reply":
        sms(REAL, CONTROL, a.body)


if __name__ == "__main__":
    main()
