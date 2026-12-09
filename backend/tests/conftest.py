import os
import tempfile

import pytest

_db = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ.update(
    DATABASE_URL=f"sqlite:///{_db}",
    ADMIN_TOKEN="test-token",
    REAL_PHONE_NUMBER="+528100000000",
    CONTROL_NUMBER="+528199999999",
    VALIDATE_TWILIO_SIGNATURE="false",
    TWILIO_ACCOUNT_SID="",
    TWILIO_AUTH_TOKEN="",
    VAPID_PUBLIC_KEY="",
    VAPID_PRIVATE_KEY="",
)

from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

AUTH = {"Authorization": "Bearer test-token"}
REAL = "+528100000000"
CONTROL = "+528199999999"


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as c:
        yield c


@pytest.fixture
def sent_sms(monkeypatch):
    """Captura los SMS salientes en lugar de mandarlos."""
    outbox: list[dict] = []
    from app import telephony

    monkeypatch.setattr(telephony, "send_sms", lambda to, from_, body: outbox.append({"to": to, "from": from_, "body": body}))
    return outbox
