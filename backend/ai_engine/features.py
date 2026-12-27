import numpy as np
import pandas as pd

from .data_generator import COMMON_PORTS

RAW = ["port", "bytes_sent", "duration", "failed_logins"]


def extract(events: pd.DataFrame) -> pd.DataFrame:
    """Validate raw events and turn them into numeric model features."""
    missing = set(RAW) - set(events.columns)
    if missing:
        raise ValueError(f"missing fields: {sorted(missing)}")
    df = events[RAW].apply(pd.to_numeric, errors="coerce")
    if df.isna().any().any() or np.isinf(df).any().any() or (df < 0).any().any():
        raise ValueError("fields must be finite, non-negative numbers")
    if (df["port"] > 65535).any():
        raise ValueError("port must be 0-65535")
    return pd.DataFrame({
        "uncommon_port": (~df["port"].isin(COMMON_PORTS)).astype(int),
        "log_bytes": np.log1p(df["bytes_sent"]),
        "log_duration": np.log1p(df["duration"]),
        "failed_logins": df["failed_logins"],
    }, index=events.index)
