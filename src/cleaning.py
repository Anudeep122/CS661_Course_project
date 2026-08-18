"""Phase 4: Data cleaning."""

import logging

import numpy as np
import pandas as pd

from src.config import NEGATIVE_ALLOWED_COLS, SHARE_MAX, SHARE_MIN, SHARE_TOLERANCE

logger = logging.getLogger(__name__)

SHARE_COLUMNS = [c for c in []]  # populated at runtime


def _get_share_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if "_share_" in c or c.endswith("_share_demand")]


def _get_absolute_energy_columns(df: pd.DataFrame) -> list[str]:
    exclude = NEGATIVE_ALLOWED_COLS | {"year"}
    patterns = ("_consumption", "_electricity", "_production", "_emissions", "primary_energy")
    cols = []
    for c in df.columns:
        if c in exclude or c in {"population", "gdp"}:
            continue
        if any(p in c for p in patterns) or c == "greenhouse_gas_emissions":
            cols.append(c)
    return cols


def clean_data(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Apply validated cleaning rules; return cleaned df and log."""
    out = df.copy()
    log = {
        "negative_values_nulled": [],
        "invalid_shares_nulled": [],
        "inconsistent_share_rows": [],
        "total_corrections": 0,
    }

    # Negative absolute energy/emissions (except allowed cols)
    abs_cols = _get_absolute_energy_columns(out)
    for col in abs_cols:
        if col not in out.columns:
            continue
        mask = out[col] < 0
        n = mask.sum()
        if n:
            out.loc[mask, col] = np.nan
            log["negative_values_nulled"].append({"column": col, "count": int(n)})

    # Negative population/GDP
    for col in ["population", "gdp"]:
        if col not in out.columns:
            continue
        mask = out[col] < 0
        n = mask.sum()
        if n:
            out.loc[mask, col] = np.nan
            log["negative_values_nulled"].append({"column": col, "count": int(n)})

    # Share columns outside [0, 100] (exclude net import share — can exceed 100%)
    share_cols = [c for c in _get_share_columns(out) if c != "net_elec_imports_share_demand"]
    for col in share_cols:
        if col not in out.columns:
            continue
        mask = (out[col] < SHARE_MIN - SHARE_TOLERANCE) | (out[col] > SHARE_MAX + SHARE_TOLERANCE)
        n = mask.sum()
        if n:
            out.loc[mask, col] = np.nan
            log["invalid_shares_nulled"].append({"column": col, "count": int(n)})

    # Zero generation with non-zero shares (flag only)
    if "electricity_generation" in out.columns:
        gen_zero = out["electricity_generation"] == 0
        for col in [c for c in share_cols if c.endswith("_share_elec")]:
            if col not in out.columns:
                continue
            inconsistent = gen_zero & (out[col].notna()) & (out[col] != 0)
            idx = out.index[inconsistent]
            for i in idx:
                log["inconsistent_share_rows"].append({
                    "country": out.at[i, "country"],
                    "year": int(out.at[i, "year"]),
                    "column": col,
                    "value": out.at[i, col],
                })

    log["total_corrections"] = sum(
        item["count"] for item in log["negative_values_nulled"] + log["invalid_shares_nulled"]
    )
    logger.info("Cleaning complete: %d corrections", log["total_corrections"])
    return out, log
