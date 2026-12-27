"""WebSocket stream of simulated events. The first message must carry the token."""
import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..auth import SECRET_KEY
from ..database import SessionLocal
from ..models import Setting, User
from ..security import read_token
from ..services import events as service
from .monitor import as_dict

router = APIRouter()


def valid(token) -> bool:
    data = read_token(token, SECRET_KEY) if isinstance(token, str) else None
    if not data:
        return False
    with SessionLocal() as db:
        user = db.get(User, data["uid"])
        return bool(user and user.token_version == data["ver"])


def interval() -> int:
    with SessionLocal() as db:
        saved = db.get(Setting, "interval_seconds")
        return int(saved.value) if saved else 3


def next_event() -> dict:
    with SessionLocal() as db:
        row, threat = service.record_event(db, service.simulated_event(), service.get_detector())
        db.commit()
        return {**as_dict(row), "detection": as_dict(threat)}


@router.websocket("/api/ws/monitor")
async def monitor(ws: WebSocket):
    await ws.accept()
    try:
        first = await asyncio.wait_for(ws.receive_json(), timeout=5)
        token = first.get("token") if isinstance(first, dict) else None
        if not valid(token):
            return await ws.close(code=4401)
        running = False
        await ws.send_json({"type": "status", "running": running})
        while True:
            try:
                message = await asyncio.wait_for(ws.receive_json(), timeout=interval() if running else None)
            except asyncio.TimeoutError:
                if not valid(token):  # logged out or expired
                    return await ws.close(code=4401)
                event = await asyncio.to_thread(next_event)
                await ws.send_json({"type": "event", "event": event})
                continue
            action = message.get("action") if isinstance(message, dict) else None
            if action in ("start", "stop"):
                running = action == "start"
                await ws.send_json({"type": "status", "running": running})
    except WebSocketDisconnect:
        pass
    except FileNotFoundError:
        await ws.close(code=1011, reason="Model not trained")
    except (ValueError, asyncio.TimeoutError):
        await ws.close(code=1003)
