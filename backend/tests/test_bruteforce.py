import os
import tempfile
import unittest

os.environ.setdefault("SECRET_KEY", "t" * 32)
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db")
try:
    from fastapi.testclient import TestClient
    from backend.auth import current_user
    from backend.main import app
    from backend.models import User
    from backend.routes.auth import failures
except ImportError:
    TestClient = None


@unittest.skipIf(TestClient is None, "web dependencies not installed")
class BruteForceTests(unittest.TestCase):
    def test_five_failures_create_alert(self):
        failures.clear()
        self.addCleanup(failures.clear)
        body = {"username": "nobody", "password": "wrong-password"}
        with TestClient(app) as client:
            codes = [client.post("/api/auth/login", json=body).status_code for _ in range(6)]
            self.assertEqual(codes, [401] * 5 + [429])
            app.dependency_overrides[current_user] = lambda: User(username="tester")
            self.addCleanup(app.dependency_overrides.clear)
            alerts = client.get("/api/auth/attack-alerts").json()
            self.assertEqual(alerts[0]["username"], "(unknown user)")
