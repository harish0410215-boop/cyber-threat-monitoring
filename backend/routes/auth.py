import time
from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import SECRET_KEY, current_user
from ..database import get_db
from ..models import ActivityLog, LoginAlert, User
from ..schemas import LoginRequest
from ..security import create_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])
failures: dict[str, list[float]] = {}  # in memory: 5 failures per 5 minutes


@router.post("/login")
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    recent = [t for t in failures.get(ip, []) if time.time() - t < 300]
    if len(recent) >= 5:
        raise HTTPException(429, "Too many attempts. Try again in 5 minutes.")
    user = db.scalar(select(User).where(User.username == body.username))
    if not user or not verify_password(body.password, user.password_hash):
        failures[ip] = recent + [time.time()]
        if len(failures[ip]) == 5:
            # Keep unknown names out: people sometimes type a password there.
            db.add(LoginAlert(username=user.username if user else "(unknown user)", ip=ip))
            db.commit()
        raise HTTPException(401, "Wrong username or password")
    failures.pop(ip, None)
    db.add(ActivityLog(username=user.username, action="login"))
    db.commit()
    token = create_token(user.id, user.token_version, SECRET_KEY)
    return {"token": token, "username": user.username}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"username": user.username}


@router.post("/logout")
def logout(user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.token_version += 1
    db.add(ActivityLog(username=user.username, action="logout"))
    db.commit()
    return {"message": "Logged out"}


@router.get("/attack-alerts")
def attack_alerts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(LoginAlert).order_by(LoginAlert.id.desc()).limit(20))
    return [{"id": a.id, "username": a.username, "ip": a.ip,
             "time": a.created_at.replace(tzinfo=timezone.utc).isoformat()} for a in rows]
