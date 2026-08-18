"""Phase 7: Data wrangling and reshaping."""

import logging

import pandas as pd

from src.config import ELECTRICITY_SOURCES, VIZ_CORE_COLUMNS

logger = logging.getLogger(__name__)

# Columns to drop from visualization dataset (redundant)
VIZ_DROP_PATTERNS = (
    "_change_twh",
    "_prod_change",
    "_cons_change_twh",
    "other_renewables_",
    "_energy_per_capita",
)

VIZ_DROP_EXPLICIT = [
    c for c in []  # filled dynamically
]


def get_redundant_columns(df: pd.DataFrame) -> list[str]:
    """Identify columns redundant for visualization."""
    redundant = []
    for col in df.columns:
        if any(p in col for p in VIZ_DROP_PATTERNS):
            redundant.append(col)
        elif col.endswith("_cons_change_pct") and col.replace("_cons_change_pct", "_electricity") in df.columns:
            redundant.append(col)
        elif "_elec_per_capita" in col:
            redundant.append(col)
        elif "_prod_per_capita" in col or "_prod_change" in col:
            redundant.append(col)
    return sorted(set(redundant))


def build_viz_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Build slim visualization-ready dataset."""
    available = [c for c in VIZ_CORE_COLUMNS if c in df.columns]
    viz = df[available].copy()

    # Memory optimization
    for col in viz.select_dtypes(include=["float64"]).columns:
        viz[col] = viz[col].astype("float32")
    for col in ["country", "iso_code", "entity_type"]:
        if col in viz.columns:
            viz[col] = viz[col].astype("category")

    logger.info("Viz dataset: %d rows x %d cols", len(viz), len(viz.columns))
    return viz


def build_filtered_views(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Create entity-filtered views."""
    views = {}
    if "entity_type" not in df.columns:
        return views
    views["countries"] = df[df["entity_type"] == "country"].copy()
    views["aggregates"] = df[df["entity_type"] != "country"].copy()
    views["world"] = df[df["entity_type"] == "world"].copy()
    return views


def to_long_format(df: pd.DataFrame) -> pd.DataFrame:
    """Reshape electricity generation by source to long format."""
    records = []
    for source in ELECTRICITY_SOURCES:
        col = f"{source}_electricity"
        if col not in df.columns:
            continue
        sub = df[["country", "year", col]].copy()
        sub = sub.rename(columns={col: "value"})
        sub["source"] = source
        sub["metric_type"] = "electricity_twh"
        records.append(sub)

    if not records:
        return pd.DataFrame(columns=["country", "year", "source", "metric_type", "value"])

    long_df = pd.concat(records, ignore_index=True)
    long_df = long_df.dropna(subset=["value"])
    logger.info("Long format: %d rows", len(long_df))
    return long_df
