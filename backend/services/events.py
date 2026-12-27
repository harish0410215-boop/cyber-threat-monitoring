"""Simulate events, run detection and store the results."""
import random
from functools import lru_cache

from ..ai_engine.data_generator import KINDS, generate
from ..ai_engine.detector import Detector
from ..models import Alert, NetworkEvent, Threat

SERVICES = {22: "SSH", 53: "DNS", 80: "HTTP", 443: "HTTPS"}


@lru_cache
def get_detector():
    return Detector()


def simulated_event() -> dict:
    kind = random.choices(KINDS, weights=[90, 4, 3, 3])[0]
    event = generate(1, kind).to_dict("records")[0]
    event["source_ip"] = f"192.0.2.{random.randint(1, 254)}"  # reserved for examples
    event["destination_ip"] = f"198.51.100.{random.randint(1, 254)}"
    event["event_type"] = SERVICES.get(event["port"], "Other")
    return event


def record_event(db, event: dict, detector):
    """Add one event, its prediction and any alert. The caller commits."""
    result = detector.predict(event)
    row = NetworkEvent(**event, is_simulated=True)
    db.add(row)
    db.flush()
    threat = Threat(event_id=row.id, **result)
    db.add(threat)
    db.flush()
    if result["classification"] != "Normal":
        db.add(Alert(threat_id=threat.id))
    return row, threat
