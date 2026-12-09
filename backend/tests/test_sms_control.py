"""Aprobar desde cualquier teléfono respondiendo un SMS: '1 CODIGO', '2 CODIGO', '3 CODIGO'."""

from .conftest import AUTH, CONTROL, REAL

ALIAS = "+528144444444"
STRANGER = "+528155555555"


def setup_alias(client):
    r = client.post("/api/aliases", json={"label": "Redes", "number": ALIAS}, headers=AUTH)
    assert r.status_code == 201


def call(client):
    return client.post("/webhooks/twilio/voice", data={"From": STRANGER, "To": ALIAS})


def reply(client, body, from_=REAL):
    return client.post("/webhooks/twilio/sms", data={"From": from_, "To": CONTROL, "Body": body})


def pending(client):
    return client.get("/api/handshakes", headers=AUTH).json()


def test_alert_sms_goes_to_real_phone_once(client, sent_sms):
    setup_alias(client)
    call(client)
    call(client)  # el mismo intento repetido no debe spamear alertas

    assert len(sent_sms) == 1
    alert = sent_sms[0]
    code = pending(client)[0]["code"]
    assert alert["to"] == REAL and alert["from"] == CONTROL
    assert STRANGER in alert["body"] and f"1 {code}" in alert["body"] and "Redes" in alert["body"]
    assert alert["body"].isascii()  # sin emojis: SMS barato y legible en teléfonos básicos


def test_approve_once_by_sms(client, sent_sms):
    setup_alias(client)
    call(client)
    code = pending(client)[0]["code"]

    r = reply(client, f"1 {code.lower()}")  # minúsculas también valen
    assert "permitido una vez" in r.text
    assert pending(client) == []
    assert "<Dial" in call(client).text


def test_block_by_sms(client, sent_sms):
    setup_alias(client)
    call(client)
    code = pending(client)[0]["code"]

    assert "bloqueado" in reply(client, f"3 {code}").text
    assert "<Reject" in call(client).text


def test_spoofed_sender_is_ignored_silently(client, sent_sms):
    setup_alias(client)
    call(client)
    code = pending(client)[0]["code"]

    r = reply(client, f"2 {code}", from_="+528166666666")
    assert "<Message" not in r.text  # ni siquiera confirma que el número de control existe
    assert len(pending(client)) == 1


def test_wrong_code_and_bad_format(client, sent_sms):
    setup_alias(client)
    call(client)

    assert "No hay ningun intento pendiente" in reply(client, "1 ZZZZZZ").text
    assert "Formato" in reply(client, "hola").text
    assert len(pending(client)) == 1


def test_control_number_rejects_calls(client):
    r = client.post("/webhooks/twilio/voice", data={"From": STRANGER, "To": CONTROL})
    assert "<Reject" in r.text


def test_push_config_reports_channels(client):
    cfg = client.get("/api/push/config", headers=AUTH).json()
    assert cfg["sms_alerts"] is True and cfg["vapid_public_key"] is None
