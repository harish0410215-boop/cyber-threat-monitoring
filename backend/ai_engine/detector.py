"""The ML model decides the classification. Severity and reason are rules."""
import joblib
import pandas as pd

from .features import extract
from .train import MODEL_PATH

MARGIN = 0.05  # normal events this close to the boundary are "Suspicious"


class Detector:
    def __init__(self, path=MODEL_PATH):
        if not path.exists():
            raise FileNotFoundError("Train first: python -m backend.ai_engine.train")
        # Load only model files you created: joblib files can run code.
        self.model = joblib.load(path)

    def predict(self, event: dict) -> dict:
        features = extract(pd.DataFrame([event]))
        decision = float(self.model.decision_function(features)[0])
        label = "Anomalous" if decision < 0 else "Suspicious" if decision < MARGIN else "Normal"
        severity, reason = assess(event, label)
        return {
            "classification": label,  # ML
            "anomaly_score": round(float(-self.model.score_samples(features)[0]), 3),  # ML
            "severity": severity,  # rule-based estimate
            "reason": reason,  # rule-based explanation
        }


def assess(event: dict, label: str):
    if label == "Normal":
        return "Low", "Model found no unusual pattern"
    checks = [
        (float(event["failed_logins"]) >= 5, "High", "many failed logins"),
        (float(event["bytes_sent"]) >= 500_000, "High", "large data transfer"),
        (int(event["port"]) > 1023 and float(event["duration"]) < 0.5, "Medium", "brief connection to uncommon port"),
    ]
    hits = [(level, text) for matched, level, text in checks if matched]
    if not hits:
        return "Low", "Unusual feature combination (no rule matched)"
    level = "High" if any(h[0] == "High" for h in hits) else "Medium"
    return level, "Rule: " + ", ".join(text for _, text in hits)
