"""Run from the project folder: python -m backend.create_admin"""
from getpass import getpass

from sqlalchemy import select

from .database import Base, SessionLocal, engine
from .models import User
from .security import hash_password

Base.metadata.create_all(engine)
username = input("Admin username: ").strip()
password = getpass("Password (8+ characters, hidden): ")
if not 3 <= len(username) <= 50 or not 8 <= len(password) <= 128:
    raise SystemExit("Username needs 3-50 characters, password 8-128.")
if password != getpass("Repeat password: "):
    raise SystemExit("Passwords do not match.")
with SessionLocal() as db:
    if db.scalar(select(User).where(User.username == username)):
        raise SystemExit("That user already exists.")
    db.add(User(username=username, password_hash=hash_password(password)))
    db.commit()
print("Admin created.")
