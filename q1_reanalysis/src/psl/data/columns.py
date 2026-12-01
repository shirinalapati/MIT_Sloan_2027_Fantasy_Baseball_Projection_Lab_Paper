"""Column cleaning and FanGraphs name normalization."""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

# FanGraphs / Savant aliases -> canonical snake_case
HITTER_RENAME = {
    "IDfg": "id_fg",
    "Name": "name",
    "Team": "team",
    "Season": "season",
    "Age": "age",
    "G": "g",
    "PA": "pa",
    "AB": "ab",
    "AVG": "avg",
    "OBP": "obp",
    "SLG": "slg",
    "OPS": "ops",
    "ISO": "iso",
    "BABIP": "babip",
    "BB%": "bb_pct",
    "K%": "k_pct",
    "wOBA": "woba",
    "wRC+": "wrc_plus",
    "Barrel%": "barrel_pct",
    "HardHit%": "hard_hit_pct",
    "EV": "ev",
    "maxEV": "max_ev",
    "LA": "la",
    "SweetSpot%": "sweet_spot_pct",
    "O-Swing%": "o_swing_pct",
    "Z-Swing%": "z_swing_pct",
    "Swing%": "swing_pct",
    "Contact%": "contact_pct",
    "Z-Contact%": "z_contact_pct",
    "O-Contact%": "o_contact_pct",
    "SwStr%": "swstr_pct",
    "Zone%": "zone_pct",
    "GB%": "gb_pct",
    "FB%": "fb_pct",
    "LD%": "ld_pct",
    "Pull%": "pull_pct",
    "Cent%": "cent_pct",
    "Oppo%": "oppo_pct",
    "xwOBA": "xwoba",
    "xBA": "xba",
    "xSLG": "xslg",
    "Bats": "bats",
    "Pos": "pos",
}

PITCHER_RENAME = {
    "IDfg": "id_fg",
    "Name": "name",
    "Team": "team",
    "Season": "season",
    "Age": "age",
    "G": "g",
    "GS": "gs",
    "IP": "ip",
    "TBF": "bf",
    "ERA": "era",
    "FIP": "fip",
    "xFIP": "xfip",
    "SIERA": "siera",
    "K%": "k_pct",
    "BB%": "bb_pct",
    "K-BB%": "k_bb_pct",
    "HR%": "hr_pct",
    "HR/9": "hr9",
    "BABIP": "babip",
    "GB%": "gb_pct",
    "FB%": "fb_pct",
    "LD%": "ld_pct",
    "LOB%": "lob_pct",
    "SwStr%": "swstr_pct",
    "Zone%": "zone_pct",
    "O-Swing%": "o_swing_pct",
    "Z-Swing%": "z_swing_pct",
    "Contact%": "contact_pct",
    "CSW%": "csw_pct",
    "FBv": "fbv",
    "Throws": "throws",
    "WHIP": "whip",
    "WAR": "war",
}

SAVANT_HITTER_RENAME = {
    "player_id": "mlbam_id",
    "last_name, first_name": "savant_name",
    "year": "season",
    "pa": "savant_pa",
    "est_woba": "xwoba",
    "est_ba": "xba",
    "est_slg": "xslg",
    "woba": "savant_woba",
    "ba": "savant_ba",
    "slg": "savant_slg",
    "avg_hit_speed": "ev",
    "max_hit_speed": "max_ev",
    "brl_percent": "barrel_pct",
    "hard_hit_percent": "hard_hit_pct",
    "avg_hit_angle": "la",
    "sweet_spot_percent": "sweet_spot_pct",
    "sprint_speed": "sprint_speed",
}

SAVANT_PITCHER_RENAME = {
    "player_id": "mlbam_id",
    "last_name, first_name": "savant_name",
    "year": "season",
    "pa": "bf_savant",
    "est_woba": "xwoba_against",
    "brl_percent": "barrel_pct_against",
    "hard_hit_percent": "hard_hit_against",
    "avg_speed": "avg_velo",
    "whiff_percent": "whiff_rate",
}


def snake(name: str) -> str:
    name = name.strip()
    name = name.replace("%", "_pct").replace("+", "_plus").replace("-", "_")
    name = re.sub(r"[^0-9a-zA-Z_]+", "_", name)
    name = re.sub(r"_+", "_", name).strip("_").lower()
    return name


def parse_height_inches(series: pd.Series) -> pd.Series:
    """Parse MLB height strings like 6' 2\" to inches."""

    def _one(val) -> float:
        if val is None or (isinstance(val, float) and np.isnan(val)):
            return np.nan
        if isinstance(val, (int, float)) and val > 20:
            return float(val)
        text = str(val)
        m = re.search(r"(\d)\s*'\s*(\d+)", text)
        if not m:
            return np.nan
        return float(int(m.group(1)) * 12 + int(m.group(2)))

    return series.map(_one)


def parse_mlb_ip(series: pd.Series) -> pd.Series:
    """MLB Stats API innings: 110.1 = 110 + 1/3, 110.2 = 110 + 2/3."""
    s = coerce_numeric(series)
    whole = np.floor(s)
    frac = np.round((s - whole) * 10)
    outs = np.where(frac <= 2, frac, np.nan)
    return whole + outs / 3.0


def coerce_numeric(series: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")
    cleaned = (
        series.astype(str)
        .str.replace("%", "", regex=False)
        .str.replace(",", "", regex=False)
        .replace({"nan": np.nan, "None": np.nan, "": np.nan, "---": np.nan})
    )
    return pd.to_numeric(cleaned, errors="coerce")


def normalize_percent(series: pd.Series) -> pd.Series:
    """Store rates on 0-1 scale. FanGraphs sometimes uses 0-100, sometimes 0-1."""
    s = coerce_numeric(series)
    if s.dropna().empty:
        return s
    mx = s.quantile(0.95)
    if mx is not None and mx > 1.5:
        return s / 100.0
    return s


RATE_HINTS = (
    "_pct",
    "avg",
    "obp",
    "slg",
    "ops",
    "iso",
    "babip",
    "woba",
    "xwoba",
    "xba",
    "xslg",
    "swstr",
    "whiff",
    "csw",
    "gs_share",
)


def apply_renames(df: pd.DataFrame, mapping: dict[str, str]) -> pd.DataFrame:
    present = {c: mapping[c] for c in df.columns if c in mapping}
    out = df.rename(columns=present)
    leftovers = [c for c in out.columns if c not in mapping.values() and c not in present.values()]
    extra = {c: snake(c) for c in leftovers}
    out = out.rename(columns=extra)
    # de-duplicate columns after rename
    out = out.loc[:, ~out.columns.duplicated()]
    return out


def convert_rates(df: pd.DataFrame, columns: list[str] | None = None) -> pd.DataFrame:
    out = df.copy()
    cols = columns or [c for c in out.columns if any(h in c for h in RATE_HINTS)]
    for c in cols:
        if c in out.columns:
            out[c] = normalize_percent(out[c])
    return out
