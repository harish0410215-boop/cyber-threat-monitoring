import tempfile
import unittest
from pathlib import Path

from backend.ai_engine.detector import Detector
from backend.ai_engine.train import evaluate, train

NORMAL = {"port": 443, "bytes_sent": 3000, "duration": 2.5, "failed_logins": 0}


class AiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = Path(tempfile.mkdtemp())
        cls.model = train(folder / "m.joblib", folder)
        cls.detector = Detector(folder / "m.joblib")

    def test_normal(self):
        self.assertEqual(self.detector.predict(NORMAL)["classification"], "Normal")

    def test_attack(self):
        result = self.detector.predict({**NORMAL, "port": 22, "failed_logins": 30})
        self.assertEqual(result["classification"], "Anomalous")
        self.assertEqual(result["severity"], "High")

    def test_rates(self):
        rates = evaluate(self.model)
        self.assertLess(rates.pop("normal"), 10)
        self.assertTrue(all(r > 80 for r in rates.values()), rates)

    def test_bad_input(self):
        for bad in ({**NORMAL, "port": 70000}, {**NORMAL, "duration": -1}, {"port": 80}):
            with self.assertRaises(ValueError):
                self.detector.predict(bad)
