"""Synthetic network events. Nothing here comes from a real network."""
import numpy as np
import pandas as pd

COMMON_PORTS = [22, 53, 80, 443]
KINDS = ["normal", "brute_force", "data_exfiltration", "port_probe"]


def generate(n: int, kind: str = "normal", seed: int | None = None) -> pd.DataFrame:
    if kind not in KINDS:
        raise ValueError(f"unknown kind: {kind}")
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({
        "port": rng.choice(COMMON_PORTS, n, p=[0.05, 0.15, 0.3, 0.5]),
        "bytes_sent": rng.lognormal(8, 0.8, n).astype(int),
        "duration": rng.gamma(2.0, 1.5, n).round(2),
        "failed_logins": rng.choice([0, 1, 2], n, p=[0.92, 0.06, 0.02]),
    })
    if kind == "brute_force":
        df["port"] = 22
        df["failed_logins"] = rng.integers(8, 40, n)
    elif kind == "data_exfiltration":
        df["bytes_sent"] = rng.integers(500_000, 5_000_000, n)
        df["duration"] = rng.uniform(30, 120, n).round(2)
    elif kind == "port_probe":
        df["port"] = rng.integers(1024, 65535, n)
        df["bytes_sent"] = rng.integers(40, 200, n)
        df["duration"] = rng.uniform(0, 0.2, n).round(2)
    return df
