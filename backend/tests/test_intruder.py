import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SECRET_KEY", "t" * 32)
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db")
try:
    import numpy as np
    from fastapi.testclient import TestClient
    from backend.auth import current_user
    from backend.database import SessionLocal
    from backend.main import app
    from backend.models import FaceProfile, User
except ImportError:
    TestClient = None


@unittest.skipIf(TestClient is None, "web dependencies not installed")
class IntruderTests(unittest.TestCase):
    def test_photo_saved_and_deleted(self):
        folder = Path(tempfile.mkdtemp())
        with TestClient(app) as client:
            app.dependency_overrides[current_user] = lambda: User(id=998, username="t")
            self.addCleanup(app.dependency_overrides.clear)
            with SessionLocal() as db:
                db.query(FaceProfile).filter(FaceProfile.user_id == 998).delete()
                db.add(FaceProfile(user_id=998, model_data="x", is_active=True))
                db.commit()
            with patch("backend.routes.face.PHOTO_DIR", folder), \
                 patch("backend.routes.face.verify_face",
                       return_value={"matched": False, "confidence": 90.0}), \
                 patch("backend.routes.face.extract_face",
                       return_value=np.zeros((200, 200), np.uint8)):
                client.post("/api/face/verify", json={"images": ["aGVsbG8="] * 5})
                alert = client.get("/api/face/alerts").json()[0]
                self.assertTrue(alert["photo"])
                url = f"/api/face/alerts/{alert['id']}"
                self.assertEqual(client.get(url + "/photo").status_code, 200)
                self.assertEqual(client.delete(url).status_code, 200)
                self.assertEqual(list(folder.iterdir()), [])
