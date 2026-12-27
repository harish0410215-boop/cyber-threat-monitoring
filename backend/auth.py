import os

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .database import get_db
from .models import User
from .security import read_token

SECRET_KEY = os.getenv("SECRET_KEY", "")
if len(SECRET_KEY) < 32:
    raise RuntimeError("Set SECRET_KEY in .env (at least 32 characters)")

bearer = HTTPBearer(auto_error=False)


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    data = read_token(credentials.credentials, SECRET_KEY) if credentials else None
    user = db.get(User, data["uid"]) if data else None
    if not user or user.token_version != data["ver"]:
        raise HTTPException(401, "Not logged in")
    return user
