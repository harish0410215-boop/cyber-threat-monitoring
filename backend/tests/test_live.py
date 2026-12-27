import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("SECRET_KEY", "t" * 32)
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db")
try:
    from fastapi.testclient import TestClient
    from backend.main import app
except ImportError:
    TestClient = None


@unittest.skipIf(TestClient is None, "web dependencies not installed")
class LiveTests(unittest.TestCase):
    def test_bad_token(self):
        from starlette.websockets import WebSocketDisconnect
        with TestClient(app) as client, client.websocket_connect("/api/ws/monitor") as ws:
            ws.send_json({"token": "bad"})
            with self.assertRaises(WebSocketDisconnect):
                ws.receive_json()

    def test_start_stop(self):
        fake = {"id": 1}
        with patch("backend.routes.live.valid", return_value=True), \
             patch("backend.routes.live.interval", return_value=0.05), \
             patch("backend.routes.live.next_event", return_value=fake), \
             TestClient(app) as client, client.websocket_connect("/api/ws/monitor") as ws:
            ws.send_json({"token": "x"})
            self.assertFalse(ws.receive_json()["running"])
            ws.send_json({"action": "start"})
            self.assertTrue(ws.receive_json()["running"])
            self.assertEqual(ws.receive_json()["event"], fake)
            ws.send_json({"action": "stop"})
            while (reply := ws.receive_json())["type"] == "event":
                pass
            self.assertFalse(reply["running"])
