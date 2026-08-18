"""Data loading utilities."""

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import CODEBOOK_PATH, RAW_DATA_PATH

logger = logging.getLogger(__name__)


def load_codebook(path: Path | None = None) -> pd.DataFrame:
    """Load OWID energy codebook."""
    path = path or CODEBOOK_PATH
    return pd.read_csv(path)


def load_raw_energy_data(path: Path | None = None) -> pd.DataFrame:
    """Load raw OWID energy CSV with standardized dtypes."""
    path = path or RAW_DATA_PATH
    logger.info("Loading raw data from %s", path)

    df = pd.read_csv(path, low_memory=False)

    # Standardize empty strings to NaN
    df.replace("", np.nan, inplace=True)

    # Explicit dtypes
    df["country"] = df["country"].astype(str)
    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    if "iso_code" in df.columns:
        df["iso_code"] = df["iso_code"].astype("string")

    numeric_cols = [c for c in df.columns if c not in {"country", "year", "iso_code"}]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    logger.info("Loaded %d rows x %d columns", len(df), len(df.columns))
    return df


def save_dataframe(df: pd.DataFrame, path: Path, **kwargs) -> None:
    """Save dataframe to CSV, creating parent directories as needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, **kwargs)
    logger.info("Saved %s (%d rows, %d cols)", path.name, len(df), len(df.columns))
