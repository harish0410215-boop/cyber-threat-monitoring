"""FastAPI entry point. Health check and authentication."""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine  # loads .env first
from .routes import auth, chat, live, monitor, face


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Cyber Threat Monitor (simulated data)", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(monitor.router)
app.include_router(live.router)
app.include_router(face.router)
app.include_router(chat.router)

@app.get("/api/health")
def health():
    return {"status": "ok", "data_mode": "simulated"}
