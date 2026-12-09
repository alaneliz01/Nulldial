"""API del panel: alias, reglas, handshakes y auditoría. Todo requiere token."""

from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import telephony
from ..config import get_settings
from ..db import get_db
from ..firewall import forward_text
from ..models import Alias, ContactLog, ContactRule, Handshake
from ..realtime import manager
from ..rules import as_utc
from ..schemas import (
    AliasCreate,
    AliasOut,
    AliasUpdate,
    AuditStats,
    HandshakeOut,
    HandshakeResolve,
    LogOut,
    RuleCreate,
    RuleOut,
)
from ..security import require_admin

router = APIRouter(prefix="/api", dependencies=[Depends(require_admin)])


def _get_alias(db: Session, alias_id: int) -> Alias:
    alias = db.get(Alias, alias_id)
    if alias is None:
        raise HTTPException(404, "alias no encontrado")
    return alias


# ---------- Alias ----------

@router.get("/aliases", response_model=list[AliasOut], tags=["aliases"])
def list_aliases(db: Session = Depends(get_db)):
    return db.scalars(select(Alias).order_by(Alias.created_at.desc())).all()


@router.post("/aliases", response_model=AliasOut, status_code=201, tags=["aliases"])
def create_alias(data: AliasCreate, db: Session = Depends(get_db)):
    fields = data.model_dump(exclude={"expires_in_hours"})
    if data.expires_in_hours:
        fields["expires_at"] = datetime.now(timezone.utc) + timedelta(hours=data.expires_in_hours)
    alias = Alias(**fields)
    db.add(alias)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "ese número ya está registrado como alias")
    return alias


@router.patch("/aliases/{alias_id}", response_model=AliasOut, tags=["aliases"])
def update_alias(alias_id: int, data: AliasUpdate, db: Session = Depends(get_db)):
    alias = _get_alias(db, alias_id)
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(alias, key, value)
    db.commit()
    return alias


@router.post("/aliases/{alias_id}/burn", response_model=AliasOut, tags=["aliases"])
def burn_alias(alias_id: int, db: Session = Depends(get_db)):
    """Kill Switch: el alias deja de existir para cualquier tercero."""
    alias = _get_alias(db, alias_id)
    alias.status = "burned"
    alias.burned_at = datetime.now(timezone.utc)
    for h in db.scalars(select(Handshake).where(Handshake.alias_id == alias.id, Handshake.status == "pending")):
        h.status = "blocked"
        h.resolved_at = alias.burned_at
    db.commit()
    manager.broadcast_from_thread("alias.burned", {"id": alias.id, "label": alias.label})
    return alias


# ---------- Reglas (whitelist / blacklist) ----------

@router.get("/rules", response_model=list[RuleOut], tags=["rules"])
def list_rules(alias_id: int | None = None, db: Session = Depends(get_db)):
    q = select(ContactRule).order_by(ContactRule.created_at.desc())
    if alias_id is not None:
        q = q.where(ContactRule.alias_id == alias_id)
    return db.scalars(q).all()


@router.post("/rules", response_model=RuleOut, status_code=201, tags=["rules"])
def create_rule(data: RuleCreate, db: Session = Depends(get_db)):
    if data.alias_id is not None:
        _get_alias(db, data.alias_id)
    rule = ContactRule(**data.model_dump())
    db.add(rule)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "ya existe una regla para ese número en ese alias")
    return rule


@router.delete("/rules/{rule_id}", status_code=204, tags=["rules"])
def delete_rule(rule_id: int, db: Session = Depends(get_db)):
    rule = db.get(ContactRule, rule_id)
    if rule is None:
        raise HTTPException(404, "regla no encontrada")
    db.delete(rule)
    db.commit()


# ---------- Handshakes ----------

@router.get("/handshakes", response_model=list[HandshakeOut], tags=["handshakes"])
def list_handshakes(status: str | None = "pending", db: Session = Depends(get_db)):
    q = select(Handshake).order_by(Handshake.created_at.desc()).limit(200)
    if status:
        q = q.where(Handshake.status == status)
    return db.scalars(q).all()


@router.post("/handshakes/{handshake_id}/resolve", response_model=HandshakeOut, tags=["handshakes"])
def resolve_handshake(handshake_id: int, data: HandshakeResolve, db: Session = Depends(get_db)):
    h = db.get(Handshake, handshake_id)
    if h is None:
        raise HTTPException(404, "handshake no encontrado")
    if h.status != "pending":
        raise HTTPException(409, f"el handshake ya fue resuelto ({h.status})")

    h.resolved_at = datetime.now(timezone.utc)
    if data.action == "allow_once":
        h.status = "allowed_once"
    else:
        h.status = "whitelisted" if data.action == "whitelist" else "blocked"
        action = "whitelist" if data.action == "whitelist" else "blacklist"
        rule = db.scalar(
            select(ContactRule).where(ContactRule.alias_id == h.alias_id, ContactRule.number == h.from_number)
        )
        if rule is None:
            db.add(ContactRule(alias_id=h.alias_id, number=h.from_number, action=action, note="desde handshake"))
        else:
            rule.action = action

    # Un SMS retenido se entrega en cuanto lo apruebas.
    if h.channel == "sms" and h.body and data.action != "block":
        settings = get_settings()
        telephony.send_sms(settings.real_phone_number, h.alias.number, forward_text(h.alias, h.from_number, h.body))
        h.pass_used = True

    db.commit()
    out = HandshakeOut.model_validate(h)
    manager.broadcast_from_thread("handshake.resolved", out.model_dump())
    return out


# ---------- Auditoría anti-OSINT ----------

@router.get("/audit/logs", response_model=list[LogOut], tags=["audit"])
def audit_logs(
    verdict: str | None = None,
    alias_id: int | None = None,
    limit: int = Query(100, le=1000),
    db: Session = Depends(get_db),
):
    q = select(ContactLog).order_by(ContactLog.created_at.desc()).limit(limit)
    if verdict:
        q = q.where(ContactLog.verdict == verdict)
    if alias_id is not None:
        q = q.where(ContactLog.alias_id == alias_id)
    return db.scalars(q).all()


@router.get("/audit/stats", response_model=AuditStats, tags=["audit"])
def audit_stats(days: int = Query(30, ge=1, le=365), db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    logs = db.scalars(select(ContactLog).where(ContactLog.created_at >= since)).all()

    tz = ZoneInfo(get_settings().timezone)
    by_hour = [0] * 24
    for log in logs:
        by_hour[as_utc(log.created_at).astimezone(tz).hour] += 1

    blocked = Counter(log.from_number for log in logs if log.verdict == "block")
    by_verdict = dict(
        db.execute(
            select(ContactLog.verdict, func.count()).where(ContactLog.created_at >= since).group_by(ContactLog.verdict)
        ).all()
    )
    return AuditStats(
        total=len(logs),
        by_verdict=by_verdict,
        top_blocked=[{"number": n, "count": c} for n, c in blocked.most_common(10)],
        by_hour=by_hour,
    )
