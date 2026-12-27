"""Run from the project folder: python -m backend.ai_engine.train"""
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest

from .data_generator import KINDS, generate
from .features import extract

DATA = Path(__file__).resolve().parent.parent / "data"
MODEL_PATH = DATA / "model.joblib"


def train(path: Path = MODEL_PATH, data_dir: Path = DATA):
    # Mostly normal traffic with about 3% unusual events. Labels are not used to train.
    parts = [generate(4850, "normal", seed=1)]
    parts += [generate(50, kind, seed=i + 2) for i, kind in enumerate(KINDS[1:])]
    events = pd.concat(parts, ignore_index=True).sample(frac=1, random_state=42)
    events.to_csv(data_dir / "training_events.csv", index=False)
    model = IsolationForest(n_estimators=200, contamination=0.03, random_state=42)
    model.fit(extract(events))
    joblib.dump(model, path)
    return model


def evaluate(model):
    """Percentage of fresh synthetic events the model flags, per kind."""
    return {kind: round(100 * float((model.predict(extract(generate(500, kind, seed=100 + i))) == -1).mean()), 1)
            for i, kind in enumerate(KINDS)}


if __name__ == "__main__":
    print("Flagged as anomalous (%):", evaluate(train()))
    print("Model saved to", MODEL_PATH)
