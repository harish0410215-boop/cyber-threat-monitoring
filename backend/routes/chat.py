"""Rule-based security chatbot: keywords pick a database query. No external AI."""
from datetime import datetime, time, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..auth import current_user
from ..database import get_db
from ..models import Alert, FaceAlert, LoginAlert, NetworkEvent, Threat, User
from .monitor import summary

router = APIRouter(prefix="/api/chat", tags=["chat"])

HELP = ("I can answer about: today's events, total events, high risk alerts, "
        "failed login attacks and unknown faces.")


class Question(BaseModel):
    message: str = Field(min_length=1, max_length=200)


def when(value):
    return value.replace(tzinfo=timezone.utc).astimezone().strftime("%d-%m-%Y %I:%M %p")


def answer(text: str, user: User, db: Session) -> str:
    text = text.lower()

    def has(*words):
        return any(w in text for w in words)

    if has("face", "unknown"):
        query = select(FaceAlert).where(FaceAlert.user_id == user.id)
        count = db.scalar(select(func.count()).select_from(query.subquery()))
        if not count:
            return "No unknown face alerts."
        last = db.scalar(query.order_by(FaceAlert.id.desc()).limit(1))
        return f"{count} unknown face alert(s). Latest: {when(last.created_at)}."
    if has("login", "brute", "password"):
        count = db.scalar(select(func.count()).select_from(LoginAlert))
        if not count:
            return "No brute-force login attempts recorded."
        last = db.scalar(select(LoginAlert).order_by(LoginAlert.id.desc()).limit(1))
        return (f"{count} brute-force alert(s). Latest: account {last.username} "
                f"from {last.ip} at {when(last.created_at)}.")
    if has("alert", "risk", "threat", "attack"):
        count = db.scalar(select(func.count()).select_from(Alert)
                          .join(Threat, Alert.threat_id == Threat.id)
                          .where(Threat.severity == "High", Alert.status != "Resolved"))
        return f"{count} open high-risk alert(s) from simulated events."
    if has("event", "today", "total", "anomal", "summary", "report", "status"):
        where, label = [], "In total"
        if has("today", "indru", "inaiku", "innaiku"):
            midnight = datetime.combine(datetime.now().date(), time.min).astimezone()
            where = [NetworkEvent.timestamp >= midnight.astimezone(timezone.utc).replace(tzinfo=None)]
            label = "Today"
        s = summary(db, *where)
        return (f"{label}: {s['total_events']} simulated events. Normal {s['normal']}, "
                f"suspicious {s['suspicious']}, anomalous {s['anomalous']}.")
    return HELP


@router.post("")
def chat(body: Question, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"reply": answer(body.message, user, db)}
