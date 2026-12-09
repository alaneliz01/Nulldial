from datetime import datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

E164 = Field(pattern=r"^\+[1-9]\d{6,14}$", examples=["+528112345678"])


class AliasCreate(BaseModel):
    label: str = Field(min_length=1, max_length=80)
    category: str = Field(default="general", max_length=40)
    number: str = E164
    allow_calls: bool = True
    allow_sms: bool = True
    window_start: time | None = None
    window_end: time | None = None
    expires_in_hours: int | None = Field(default=None, ge=1, le=24 * 365)


class AliasUpdate(BaseModel):
    label: str | None = Field(default=None, max_length=80)
    category: str | None = Field(default=None, max_length=40)
    allow_calls: bool | None = None
    allow_sms: bool | None = None
    window_start: time | None = None
    window_end: time | None = None
    expires_at: datetime | None = None


class AliasOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    category: str
    number: str
    status: str
    allow_calls: bool
    allow_sms: bool
    window_start: time | None
    window_end: time | None
    expires_at: datetime | None
    created_at: datetime
    burned_at: datetime | None


class RuleCreate(BaseModel):
    alias_id: int | None = None
    number: str = E164
    action: Literal["whitelist", "blacklist"]
    allow_calls: bool = True
    allow_sms: bool = True
    window_start: time | None = None
    window_end: time | None = None
    note: str = Field(default="", max_length=200)


class RuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    alias_id: int | None
    number: str
    action: str
    allow_calls: bool
    allow_sms: bool
    window_start: time | None
    window_end: time | None
    note: str
    created_at: datetime


class HandshakeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    alias_id: int
    from_number: str
    channel: str
    body: str | None
    code: str
    status: str
    created_at: datetime
    resolved_at: datetime | None


class HandshakeResolve(BaseModel):
    action: Literal["allow_once", "whitelist", "block"]


class PushKeys(BaseModel):
    p256dh: str = Field(max_length=200)
    auth: str = Field(max_length=100)


class PushSubscribe(BaseModel):
    endpoint: str = Field(pattern=r"^https://", max_length=2000)
    keys: PushKeys


class PushUnsubscribe(BaseModel):
    endpoint: str


class LogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    alias_id: int | None
    alias_number: str
    from_number: str
    channel: str
    verdict: str
    reason: str
    created_at: datetime


class AuditStats(BaseModel):
    total: int
    by_verdict: dict[str, int]
    top_blocked: list[dict]
    by_hour: list[int]  # 24 posiciones, hora local
