import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SECRET_KEY", "t" * 32)
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db")
try:
    from fastapi.testclient import TestClient
    from backend.auth import current_user
    from backend.main import app
    from backend.models import User
    from backend.routes.monitor import detector
except ImportError:
    TestClient = None


@unittest.skipIf(TestClient is None, "web dependencies not installed")
class MonitorTests(unittest.TestCase):
    def test_flow(self):
        from backend.ai_engine.detector import Detector
        from backend.ai_engine.train import train
        folder = Path(tempfile.mkdtemp())
        train(folder / "m.joblib", folder)
        model = Detector(folder / "m.joblib")
        with TestClient(app) as client:
            self.assertEqual(client.get("/api/stats").status_code, 401)
            app.dependency_overrides[current_user] = lambda: User(username="tester")
            app.dependency_overrides[detector] = lambda: model
            self.addCleanup(app.dependency_overrides.clear)
            self.assertEqual(client.post("/api/events/simulate?count=100").status_code, 200)
            stats = client.get("/api/stats").json()
            self.assertGreaterEqual(stats["total_events"], 100)
            alerts = client.get("/api/alerts?status=New").json()
            self.assertTrue(alerts)
            url = f"/api/alerts/{alerts[0]['id']}"
            self.assertEqual(client.patch(url, json={"status": "Resolved"}).status_code, 200)
            self.assertEqual(client.patch(url, json={"status": "Acknowledged"}).status_code, 409)
            for path in ("events", "analytics", "reports/daily", "settings"):
                self.assertEqual(client.get(f"/api/{path}").status_code, 200, path)
            self.assertEqual(client.put("/api/settings", json={"language": "xx"}).status_code, 422)
            self.assertEqual(client.post("/api/detect", json={"port": -1}).status_code, 422)
