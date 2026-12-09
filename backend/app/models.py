from datetime import datetime, time, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Alias(Base):
    """Identidad desechable: el único número que ve el mundo exterior."""

    __tablename__ = "aliases"

    id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str] = mapped_column(String(80))
    category: Mapped[str] = mapped_column(String(40), default="general")
    number: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(10), default="active")  # active | burned
    allow_calls: Mapped[bool] = mapped_column(Boolean, default=True)
    allow_sms: Mapped[bool] = mapped_column(Boolean, default=True)
    window_start: Mapped[time | None] = mapped_column(Time, nullable=True)
    window_end: Mapped[time | None] = mapped_column(Time, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    burned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    rules: Mapped[list["ContactRule"]] = relationship(back_populates="alias", cascade="all, delete-orphan")


class ContactRule(Base):
    """Whitelist / blacklist por número. alias_id NULL = regla global."""

    __tablename__ = "contact_rules"
    __table_args__ = (UniqueConstraint("alias_id", "number", name="uq_rule_alias_number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    alias_id: Mapped[int | None] = mapped_column(ForeignKey("aliases.id"), nullable=True, index=True)
    number: Mapped[str] = mapped_column(String(20), index=True)
    action: Mapped[str] = mapped_column(String(10))  # whitelist | blacklist
    allow_calls: Mapped[bool] = mapped_column(Boolean, default=True)
    allow_sms: Mapped[bool] = mapped_column(Boolean, default=True)
    window_start: Mapped[time | None] = mapped_column(Time, nullable=True)
    window_end: Mapped[time | None] = mapped_column(Time, nullable=True)
    note: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    alias: Mapped[Alias | None] = relationship(back_populates="rules")


class Handshake(Base):
    """Petición de contacto retenida a la espera de tu decisión."""

    __tablename__ = "handshakes"

    id: Mapped[int] = mapped_column(primary_key=True)
    alias_id: Mapped[int] = mapped_column(ForeignKey("aliases.id"), index=True)
    from_number: Mapped[str] = mapped_column(String(20), index=True)
    channel: Mapped[str] = mapped_column(String(5))  # call | sms
    body: Mapped[str | None] = mapped_column(Text, nullable=True)  # SMS retenido
    # Código de un solo uso para aprobar por SMS: sin él, falsificar tu número no sirve.
    code: Mapped[str] = mapped_column(String(8), index=True, default="")
    # pending | allowed_once | whitelisted | blocked
    status: Mapped[str] = mapped_column(String(15), default="pending", index=True)
    pass_used: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    alias: Mapped[Alias] = relationship()


class PushSubscription(Base):
    """Un dispositivo (teléfono, tablet, computadora) que recibe alertas push."""

    __tablename__ = "push_subscriptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    endpoint: Mapped[str] = mapped_column(Text, unique=True)
    p256dh: Mapped[str] = mapped_column(String(200))
    auth: Mapped[str] = mapped_column(String(100))
    user_agent: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ContactLog(Base):
    """Bitácora de auditoría anti-OSINT: cada intento, permitido o no."""

    __tablename__ = "contact_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    alias_id: Mapped[int | None] = mapped_column(ForeignKey("aliases.id"), nullable=True, index=True)
    alias_number: Mapped[str] = mapped_column(String(20))
    from_number: Mapped[str] = mapped_column(String(20), index=True)
    channel: Mapped[str] = mapped_column(String(5))
    verdict: Mapped[str] = mapped_column(String(10), index=True)
    reason: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

