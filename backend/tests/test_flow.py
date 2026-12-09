"""Flujo completo: alias -> llamada desconocida -> handshake -> aprobar -> kill switch."""

import os
import tempfile

_db = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ.update(
    DATABASE_URL=f"sqlite:///{_db}",
    ADMIN_TOKEN="test-token",
    REAL_PHONE_NUMBER="+528100000000",
    VALIDATE_TWILIO_SIGNATURE="false",
)

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

AUTH = {"Authorization": "Bearer test-token"}
ALIAS = "+528111111111"
STRANGER = "+528122222222"


def call(client, from_=STRANGER, to=ALIAS):
    return client.post("/webhooks/twilio/voice", data={"From": from_, "To": to})


def test_full_flow():
    with TestClient(app) as client:
        assert client.get("/api/aliases").status_code == 401

        r = client.post("/api/aliases", json={"label": "Entregas", "category": "entregas", "number": ALIAS}, headers=AUTH)
        assert r.status_code == 201, r.text
        alias_id = r.json()["id"]

        # Desconocido: se cuelga y se crea un handshake
        r = call(client)
        assert "<Hangup" in r.text and "+528100000000" not in r.text
        pending = client.get("/api/handshakes", headers=AUTH).json()
        assert len(pending) == 1
        hid = pending[0]["id"]

        # Aprobar una vez -> la siguiente llamada pasa, la de después vuelve a handshake
        assert client.post(f"/api/handshakes/{hid}/resolve", json={"action": "allow_once"}, headers=AUTH).status_code == 200
        assert "<Dial" in call(client).text
        assert "<Hangup" in call(client).text

        # Whitelist -> pasa siempre
        hid2 = client.get("/api/handshakes", headers=AUTH).json()[0]["id"]
        client.post(f"/api/handshakes/{hid2}/resolve", json={"action": "whitelist"}, headers=AUTH)
        assert "<Dial" in call(client).text

        # SMS de desconocido: retenido, sin respuesta al remitente
        r = client.post("/webhooks/twilio/sms", data={"From": "+528133333333", "To": ALIAS, "Body": "Tu código es 1234"})
        assert "<Message" not in r.text

        # Kill switch -> todo rechazado, incluso la whitelist
        assert client.post(f"/api/aliases/{alias_id}/burn", headers=AUTH).json()["status"] == "burned"
        assert "<Reject" in call(client).text

        stats = client.get("/api/audit/stats", headers=AUTH).json()
        # 2 llamadas + 1 SMS en handshake, 2 permitidas (pase único + whitelist), 1 rechazada tras el kill switch
        assert stats["total"] == 6
        assert stats["by_verdict"] == {"handshake": 3, "allow": 2, "block": 1}
