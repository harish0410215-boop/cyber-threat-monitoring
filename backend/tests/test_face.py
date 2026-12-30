import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("SECRET_KEY", "t" * 32)
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db")
try:
    from fastapi.testclient import TestClient
    from backend.auth import current_user
    from backend.database import SessionLocal
    from backend.main import app
    from backend.models import FaceProfile, User
except ImportError:
    TestClient = None


@unittest.skipIf(TestClient is None, "web dependencies not installed")
class FaceTests(unittest.TestCase):
    def test_unknown_face_creates_alert(self):
        body = {"images": ["aGVsbG8="] * 5}
        with TestClient(app) as client:
            self.assertEqual(client.post("/api/face/verify", json=body).status_code, 401)
            app.dependency_overrides[current_user] = lambda: User(id=999, username="t")
            self.addCleanup(app.dependency_overrides.clear)
            with SessionLocal() as db:
                db.query(FaceProfile).filter(FaceProfile.user_id == 999).delete()
                db.add(FaceProfile(user_id=999, model_data="x", is_active=True))
                db.commit()
            with patch("backend.routes.face.verify_face",
                       return_value={"matched": False, "confidence": 90.0}):
                result = client.post("/api/face/verify", json=body).json()
            self.assertFalse(result["matched"])
            self.assertTrue(client.get("/api/face/alerts").json())
