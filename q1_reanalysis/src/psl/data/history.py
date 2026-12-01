"""Leakage-safe multi-year representations of season-t features.

Only prior and current seasons of the same player are used. No t+1 values.
Missing history (rookies) is filled with the current-season value for weighted
averages so coverage does not silently drop young players; lag/yoy remain missing
when a prior season does not exist.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from psl.data.columns import coerce_numeric


def add_history_features(
    df: pd.DataFrame,
    columns: list[str],
    weight_col: str,
    id_col: str = "mlbam_id",
    variants: tuple[str, ...] = ("lag1", "w2", "w3", "yoy", "z"),
) -> pd.DataFrame:
    out = df.copy()
    out = out.sort_values([id_col, "season"])
    g = out.groupby(id_col, sort=False)
    w = coerce_numeric(out[weight_col]) if weight_col in out.columns else pd.Series(1.0, index=out.index)
    w = w.clip(lower=1.0)
    w1 = g[weight_col].shift(1) if weight_col in out.columns else pd.Series(np.nan, index=out.index)
    w1 = coerce_numeric(w1).clip(lower=1.0)
    w2s = g[weight_col].shift(2) if weight_col in out.columns else pd.Series(np.nan, index=out.index)
    w2s = coerce_numeric(w2s).clip(lower=1.0)

    for col in columns:
        if col not in out.columns:
            continue
        x = coerce_numeric(out[col])
        x1 = g[col].shift(1)
        x1 = coerce_numeric(x1)
        x2 = g[col].shift(2)
        x2 = coerce_numeric(x2)
        if "lag1" in variants:
            out[f"{col}_lag1"] = x1
        if "w2" in variants:
            num = x * w + x1 * w1
            den = w + w1.where(x1.notna(), 0.0)
            w2 = num / den.replace(0, np.nan)
            out[f"{col}_w2"] = w2.where(x1.notna(), x)
        if "w3" in variants:
            num = x * w + x1.fillna(0) * w1.fillna(0) + x2.fillna(0) * w2s.fillna(0)
            den = w + w1.where(x1.notna(), 0.0) + w2s.where(x2.notna(), 0.0)
            w3 = num / den.replace(0, np.nan)
            out[f"{col}_w3"] = w3.fillna(out.get(f"{col}_w2", x)).fillna(x)
        if "yoy" in variants:
            out[f"{col}_yoy"] = x - x1
        if "z" in variants:
            mu = out.groupby("season")[col].transform(lambda s: coerce_numeric(s).mean())
            sd = out.groupby("season")[col].transform(lambda s: coerce_numeric(s).std())
            out[f"{col}_z"] = (x - mu) / sd.replace(0, np.nan)
    return out
