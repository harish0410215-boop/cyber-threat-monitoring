import os
import tempfile
import unittest

os.environ["SECRET_KEY"] = "t" * 32
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
try:
    from fastapi.testclient import TestClient
    from backend.database import SessionLocal
    from backend.main import app
    from backend.models import User
    from backend.security import hash_password
except ImportError:
    TestClient = None


@unittest.skipIf(TestClient is None, "web dependencies not installed")
class ApiTests(unittest.TestCase):
    def test_login_flow(self):
        with TestClient(app) as client:
            with SessionLocal() as db:
                db.add(User(username="admin", password_hash=hash_password("test-pass-123")))
                db.commit()
            self.assertEqual(client.get("/api/auth/me").status_code, 401)
            bad = client.post("/api/auth/login", json={"username": "admin", "password": "wrong-pass"})
            self.assertEqual(bad.status_code, 401)
            good = client.post("/api/auth/login", json={"username": "admin", "password": "test-pass-123"})
            headers = {"Authorization": f"Bearer {good.json()['token']}"}
            self.assertEqual(client.get("/api/auth/me", headers=headers).status_code, 200)
            client.post("/api/auth/logout", headers=headers)
            self.assertEqual(client.get("/api/auth/me", headers=headers).status_code, 401)
