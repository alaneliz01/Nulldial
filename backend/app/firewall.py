"""Une el motor de reglas con la base de datos: busca, decide y registra."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import rules
from .config import get_settings
from .models import Alias, ContactLog, ContactRule, Handshake
from .rules import AliasPolicy, Channel, ContactAction, ContactPolicy, Decision, Verdict


@dataclass
class InboundResult:
    decision: Decision
    alias: Alias | None
    handshake: Handshake | None = None


def alias_policy(a: Alias) -> AliasPolicy:
    return AliasPolicy(
        active=a.status == "active",
        allow_calls=a.allow_calls,
        allow_sms=a.allow_sms,
        window_start=a.window_start,
        window_end=a.window_end,
        expires_at=a.expires_at,
    )


def contact_policy(r: ContactRule) -> ContactPolicy:
    return ContactPolicy(
        action=ContactAction(r.action),
        allow_calls=r.allow_calls,
        allow_sms=r.allow_sms,
        window_start=r.window_start,
        window_end=r.window_end,
    )


def find_rule(db: Session, alias_id: int, number: str) -> ContactRule | None:
    """La regla específica del alias gana sobre la global."""
    specific = db.scalar(select(ContactRule).where(ContactRule.alias_id == alias_id, ContactRule.number == number))
    if specific is not None:
        return specific
    return db.scalar(select(ContactRule).where(ContactRule.alias_id.is_(None), ContactRule.number == number))


def find_one_time_pass(db: Session, alias_id: int, number: str, channel: Channel, now: datetime) -> Handshake | None:
    ttl = timedelta(minutes=get_settings().one_time_pass_minutes)
    candidates = db.scalars(
        select(Handshake).where(
            Handshake.alias_id == alias_id,
            Handshake.from_number == number,
            Handshake.channel == channel.value,
            Handshake.status == "allowed_once",
            Handshake.pass_used.is_(False),
        )
    )
    for h in candidates:
        if h.resolved_at and rules.as_utc(h.resolved_at) + ttl >= now:
            return h
    return None


def process_inbound(
    db: Session, alias_number: str, from_number: str, channel: Channel, body: str | None = None
) -> InboundResult:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    local_time = now.astimezone(ZoneInfo(settings.timezone)).time()

    alias = db.scalar(select(Alias).where(Alias.number == alias_number))
    rule = find_rule(db, alias.id, from_number) if alias else None
    one_time = find_one_time_pass(db, alias.id, from_number, channel, now) if alias and rule is None else None

    decision = rules.evaluate(
        alias_policy(alias) if alias else None,
        contact_policy(rule) if rule else None,
        channel,
        now_utc=now,
        local_time=local_time,
        has_one_time_pass=one_time is not None,
    )

    if one_time is not None and decision.verdict is Verdict.ALLOW:
        one_time.pass_used = True

    handshake = None
    if decision.verdict is Verdict.HANDSHAKE and alias is not None:
        # Un solo handshake pendiente por número+alias+canal para no inundar el panel.
        handshake = db.scalar(
            select(Handshake).where(
                Handshake.alias_id == alias.id,
                Handshake.from_number == from_number,
                Handshake.channel == channel.value,
                Handshake.status == "pending",
            )
        )
        if handshake is None:
            handshake = Handshake(alias_id=alias.id, from_number=from_number, channel=channel.value, body=body)
            db.add(handshake)
        elif body:
            handshake.body = f"{handshake.body}\n{body}" if handshake.body else body

    db.add(
        ContactLog(
            alias_id=alias.id if alias else None,
            alias_number=alias_number,
            from_number=from_number,
            channel=channel.value,
            verdict=decision.verdict.value,
            reason=decision.reason,
        )
    )
    db.commit()
    return InboundResult(decision=decision, alias=alias, handshake=handshake)


def forward_text(alias: Alias, from_number: str, body: str) -> str:
    return f"[NullDial · {alias.label}] {from_number}: {body}"
