"""Phase 3: Missing value treatment plan."""

import logging
from pathlib import Path

import pandas as pd

from src.config import POPULATION_GDP_FFILL_MAX_GAP, REPORTS_DIR

logger = logging.getLogger(__name__)


def recommend_missing_action(col: str) -> tuple[str, str]:
    """Recommend missing value treatment for a column."""
    if col in {"country", "year", "iso_code", "entity_type"}:
        return "keep_missing", "Identifier columns must never be imputed"

    if col in {"population", "gdp"}:
        return (
            "conditional_forward_fill",
            "Keep missing for aggregates; optional within-country forward-fill for gaps <= 2 years",
        )

    if "_share_" in col or col.endswith("_share_demand"):
        return "keep_missing", "Share cannot be reliably derived without totals; absence is meaningful"

    if "_per_capita" in col or col in {"per_capita_electricity", "energy_per_gdp"}:
        return "keep_missing", "OWID-derived per-capita values; re-deriving risks inconsistency"

    if "_change_pct" in col or "_change_twh" in col:
        return "keep_missing", "First observation year and sparse reporting produce inherent NaN"

    if col in {"greenhouse_gas_emissions", "carbon_intensity_elec"}:
        return "keep_missing", "Ember coverage starts later; structural missingness"

    if any(col.startswith(p) for p in ("solar_", "wind_", "biofuel_")):
        return "keep_missing", "Technology not deployed or not reported in early years"

    if "_consumption" in col or "_electricity" in col or "_production" in col:
        return "keep_missing", "Absence indicates no reporting or technology not deployed"

    if col in {"primary_energy_consumption", "energy_per_capita", "fossil_fuel_consumption"}:
        return "keep_missing", "Structural missingness for early years and incomplete reporters"

    return "keep_missing", "Default: preserve structural missingness for visual analytics"


def build_missing_value_plan(df: pd.DataFrame) -> pd.DataFrame:
    """Build missing value treatment plan for all columns."""
    records = []
    for col in df.columns:
        action, reason = recommend_missing_action(col)
        missing = df[col].isna().sum()
        records.append({
            "column": col,
            "missing_count": int(missing),
            "missing_pct": round(missing / len(df) * 100, 2),
            "treatment": action,
            "reason": reason,
        })
    return pd.DataFrame(records)


def apply_missing_value_treatment(df: pd.DataFrame) -> pd.DataFrame:
    """Apply only approved missing value treatments (minimal imputation)."""
    out = df.copy()
    filled_log = []

    # Conditional forward-fill for population and gdp on country rows only
    country_mask = out["entity_type"] == "country" if "entity_type" in out.columns else out["iso_code"].notna()
    for col in ["population", "gdp"]:
        if col not in out.columns:
            continue
        country_df = out.loc[country_mask].sort_values(["country", "year"])
        filled = country_df.groupby("country")[col].transform(
            lambda s: s.ffill(limit=POPULATION_GDP_FFILL_MAX_GAP)
        )
        n_filled = (country_df[col].isna() & filled.notna()).sum()
        out.loc[country_mask, col] = filled.values
        if n_filled:
            filled_log.append({"column": col, "values_filled": int(n_filled), "method": "forward_fill_limit_2"})

    logger.info("Missing value treatment applied; fills: %s", filled_log)
    return out, filled_log
