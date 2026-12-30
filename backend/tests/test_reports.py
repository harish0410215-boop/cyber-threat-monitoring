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
class ReportTests(unittest.TestCase):
    def test_report(self):
        url = "/api/reports/events?start=2000-01-01T00:00:00Z&end=2000-01-02T00:00:00Z"
        with TestClient(app) as client:
            self.assertEqual(client.get(url).status_code, 401)
            app.dependency_overrides[current_user] = lambda: User(username="tester")
            self.addCleanup(app.dependency_overrides.clear)
            self.assertEqual(client.get(url).json(), [])
            self.assertEqual(client.get(url + "&severity=Bad").status_code, 422)
