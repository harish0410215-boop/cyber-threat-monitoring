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
except ImportError:
    TestClient = None


@unittest.skipIf(TestClient is None, "web dependencies not installed")
class ChatTests(unittest.TestCase):
    def test_chat(self):
        with TestClient(app) as client:
            self.assertEqual(client.post("/api/chat", json={"message": "hi"}).status_code, 401)
            app.dependency_overrides[current_user] = lambda: User(id=1, username="tester")
            self.addCleanup(app.dependency_overrides.clear)
            for question in ("today events", "high risk alerts", "login attacks", "unknown faces", "hi"):
                reply = client.post("/api/chat", json={"message": question})
                self.assertEqual(reply.status_code, 200, question)
                self.assertTrue(reply.json()["reply"])
