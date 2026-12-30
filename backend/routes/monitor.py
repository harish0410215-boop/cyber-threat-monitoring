from datetime import date, datetime, time, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..auth import current_user
from ..database import get_db
from ..models import ActivityLog, Alert, NetworkEvent, Setting, Threat, User
from ..services import events as service

# Every route here needs a login.
router = APIRouter(prefix="/api", tags=["monitor"], dependencies=[Depends(current_user)])


class EventIn(BaseModel):
    port: int = Field(ge=0, le=65535)
    bytes_sent: int = Field(ge=0, le=10**12)
    duration: float = Field(ge=0, le=86400, allow_inf_nan=False)
    failed_logins: int = Field(ge=0, le=10000)


class AlertUpdate(BaseModel):
    status: Literal["Acknowledged", "Resolved"]


class SettingsIn(BaseModel):
    language: Literal["en", "ta"] = "en"
    interval_seconds: int = Field(3, ge=1, le=60)


def detector():
    try:
        return service.get_detector()
    except FileNotFoundError as err:
        raise HTTPException(503, str(err))


def as_dict(row):
    data = {c.name: getattr(row, c.name) for c in row.__table__.columns}
    for key, value in data.items():
        if isinstance(value, datetime):
            data[key] = value.replace(tzinfo=timezone.utc).isoformat()
    return data


@router.post("/detect")
def detect(body: EventIn, model=Depends(detector)):
    """Check one event without saving it."""
    return model.predict(body.model_dump())


@router.post("/events/simulate")
def simulate(count: int = Query(10, ge=1, le=100), db: Session = Depends(get_db),
             model=Depends(detector)):
    for _ in range(count):
        service.record_event(db, service.simulated_event(), model)
    db.commit()
    return {"created": count, "simulated": True}


@router.get("/events")
def events(limit: int = Query(50, ge=1, le=500), db: Session = Depends(get_db)):
    query = (select(NetworkEvent, Threat).join(Threat, Threat.event_id == NetworkEvent.id)
             .order_by(NetworkEvent.id.desc()).limit(limit))
    return [{**as_dict(e), "detection": as_dict(t)} for e, t in db.execute(query)]


@router.get("/alerts")
def alerts(status: Literal["New", "Acknowledged", "Resolved"] | None = None,
           limit: int = Query(50, ge=1, le=500), db: Session = Depends(get_db)):
    query = (select(Alert, Threat, NetworkEvent)
             .join(Threat, Alert.threat_id == Threat.id)
             .join(NetworkEvent, Threat.event_id == NetworkEvent.id)
             .order_by(Alert.id.desc()).limit(limit))
    if status:
        query = query.where(Alert.status == status)
    return [{**as_dict(a), "detection": as_dict(t), "event": as_dict(e)}
            for a, t, e in db.execute(query)]


@router.patch("/alerts/{alert_id}")
def update_alert(alert_id: int, body: AlertUpdate, db: Session = Depends(get_db),
                 user: User = Depends(current_user)):
    alert = db.get(Alert, alert_id)
    if not alert:
        raise HTTPException(404, "Alert not found")
    if alert.status == "Resolved" or alert.status == body.status:
        raise HTTPException(409, f"Alert is already {alert.status}")
    alert.status = body.status
    db.add(ActivityLog(username=user.username, action=f"alert {alert_id} {body.status}"))
    db.commit()
    return as_dict(alert)


def counts(db, column, *where):
    return dict(db.execute(select(column, func.count()).where(*where).group_by(column)).all())


def summary(db, *where):
    """Counts for all events, or those matching the NetworkEvent filters."""
    def joined(column):
        query = (select(column, func.count()).select_from(Threat)
                 .join(NetworkEvent, Threat.event_id == NetworkEvent.id)
                 .where(*where).group_by(column))
        return dict(db.execute(query).all())

    classes, severity = joined(Threat.classification), joined(Threat.severity)
    return {
        "total_events": sum(classes.values()),
        "normal": classes.get("Normal", 0),
        "suspicious": classes.get("Suspicious", 0),
        "anomalous": classes.get("Anomalous", 0),
        "severity": {level: severity.get(level, 0) for level in ("Low", "Medium", "High")},
        "simulated": True,
    }


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    high = db.scalar(select(func.count()).select_from(Alert).join(Threat, Alert.threat_id == Threat.id)
                     .where(Threat.severity == "High", Alert.status != "Resolved"))
    return {**summary(db), "open_high_alerts": high, "alert_status": counts(db, Alert.status)}


@router.get("/analytics")
def analytics(db: Session = Depends(get_db)):
    minute = func.strftime("%Y-%m-%d %H:%M", NetworkEvent.timestamp)
    timeline = db.execute(select(minute, func.count()).group_by(minute)
                          .order_by(minute.desc()).limit(30)).all()
    return {
        "events_per_minute_utc": [{"time": t, "count": n} for t, n in reversed(timeline)],
        "event_types": counts(db, NetworkEvent.event_type),
        **summary(db),
    }


@router.get("/reports/daily")
def daily_report(day: date | None = None, db: Session = Depends(get_db)):
    day = day or datetime.now(timezone.utc).date()
    start = datetime.combine(day, time.min)
    return {"date_utc": day.isoformat(), **summary(
        db, NetworkEvent.timestamp >= start, NetworkEvent.timestamp < start + timedelta(days=1))}


@router.get("/settings")
def get_settings(db: Session = Depends(get_db)):
    saved = {s.key: s.value for s in db.scalars(select(Setting))}
    return SettingsIn(**saved)


@router.put("/settings")
def save_settings(body: SettingsIn, db: Session = Depends(get_db)):
    for key, value in body.model_dump().items():
        db.merge(Setting(key=key, value=str(value)))
    db.commit()
    return body


@router.get("/reports/events")
def report_events(start: datetime, end: datetime,
                  severity: Literal["Low", "Medium", "High"] | None = None,
                  db: Session = Depends(get_db)):
    """Events between two times, newest first (at most 5000)."""
    def utc(value):  # the database stores UTC without a time zone
        return value.astimezone(timezone.utc).replace(tzinfo=None) if value.tzinfo else value

    query = (select(NetworkEvent, Threat).join(Threat, Threat.event_id == NetworkEvent.id)
             .where(NetworkEvent.timestamp >= utc(start), NetworkEvent.timestamp < utc(end))
             .order_by(NetworkEvent.id.desc()).limit(5000))
    if severity:
        query = query.where(Threat.severity == severity)
    return [{**as_dict(e), "detection": as_dict(t)} for e, t in db.execute(query)]
