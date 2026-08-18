"""Phase 9: Feature engineering for visualization."""

import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def _safe_div(num: pd.Series, denom: pd.Series) -> pd.Series:
    with np.errstate(divide="ignore", invalid="ignore"):
        result = num / denom
    result = result.replace([np.inf, -np.inf], np.nan)
    return result


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add visualization-useful engineered features."""
    out = df.copy()

    # Decade
    out["decade"] = (out["year"] // 10) * 10

    # Rename / alias for clarity
    if "renewables_share_elec" in out.columns:
        out["renewable_share_elec"] = out["renewables_share_elec"]
    if "fossil_share_elec" in out.columns:
        out["fossil_share_elec_viz"] = out["fossil_share_elec"]
    elif "low_carbon_share_elec" in out.columns:
        out["fossil_share_elec_viz"] = 100 - out["low_carbon_share_elec"]

    if "low_carbon_share_elec" in out.columns:
        out["clean_energy_share_elec"] = out["low_carbon_share_elec"]

    # Ratios and per-capita
    if "renewables_electricity" in out.columns and "fossil_electricity" in out.columns:
        out["renewable_to_fossil_ratio"] = _safe_div(out["renewables_electricity"], out["fossil_electricity"])

    if "greenhouse_gas_emissions" in out.columns and "population" in out.columns:
        out["carbon_per_capita"] = _safe_div(out["greenhouse_gas_emissions"] * 1e6, out["population"])

    if "gdp" in out.columns and "population" in out.columns:
        out["gdp_per_capita"] = _safe_div(out["gdp"], out["population"])

    if "primary_energy_consumption" in out.columns and "gdp" in out.columns:
        out["energy_intensity"] = _safe_div(out["primary_energy_consumption"], out["gdp"])

    if "greenhouse_gas_emissions" in out.columns and "primary_energy_consumption" in out.columns:
        out["carbon_intensity_energy"] = _safe_div(out["greenhouse_gas_emissions"], out["primary_energy_consumption"])

    # YoY growth per country
    if "renewables_electricity" in out.columns:
        out["renewable_yoy_growth"] = (
            out.groupby("country")["renewables_electricity"].pct_change(fill_method=None) * 100
        )

    # Energy transition index (composite)
    if all(c in out.columns for c in ["renewables_share_elec", "carbon_intensity_elec", "low_carbon_share_elec"]):
        ci = out["carbon_intensity_elec"]
        ci_norm = ci.max() - ci  # lower intensity = better
        ci_norm = _safe_div(ci_norm, ci_norm.max()) * 100
        out["energy_transition_index"] = (
            0.4 * out["renewables_share_elec"].fillna(0)
            + 0.3 * ci_norm.fillna(0)
            + 0.3 * out["low_carbon_share_elec"].fillna(0)
        )

    # 5-year rolling mean of renewable share diff
    if "renewables_share_elec" in out.columns:
        diff = out.groupby("country")["renewables_share_elec"].diff()
        out["renewable_adoption_rate"] = (
            diff.groupby(out["country"]).transform(lambda s: s.rolling(5, min_periods=1).mean())
        )

    # Validation totals
    renew_cols = [c for c in ["hydro_electricity", "solar_electricity", "wind_electricity", "biofuel_electricity", "other_renewable_electricity"] if c in out.columns]
    if renew_cols:
        out["total_renewable_elec"] = out[renew_cols].sum(axis=1, min_count=1)

    if "fossil_electricity" in out.columns:
        out["total_fossil_elec"] = out["fossil_electricity"]

    logger.info("Feature engineering complete: %d columns", len(out.columns))
    return out


def feature_engineering_report() -> pd.DataFrame:
    """Document engineered features."""
    features = [
        ("decade", "floor(year/10)*10", "Decade filter / color grouping", "Time slider, facet charts"),
        ("renewable_share_elec", "renewables_share_elec", "Clearer naming for dashboard", "KPI cards, choropleth"),
        ("fossil_share_elec_viz", "fossil_share_elec or 100-low_carbon", "Fossil dominance view", "Dual-axis charts"),
        ("clean_energy_share_elec", "low_carbon_share_elec", "Transition progress", "Progress bars"),
        ("renewable_to_fossil_ratio", "renewables_electricity / fossil_electricity", "Transition pace", "Scatter plots"),
        ("carbon_per_capita", "emissions_Mt * 1e6 / population", "Emissions burden", "Choropleth map"),
        ("gdp_per_capita", "gdp / population", "Economic development context", "Scatter axis"),
        ("energy_intensity", "primary_energy / gdp", "Efficiency", "Bubble chart size"),
        ("carbon_intensity_energy", "emissions / primary_energy", "Emissions efficiency", "Ranking table"),
        ("renewable_yoy_growth", "pct_change renewables_electricity", "Growth momentum", "Bar charts"),
        ("energy_transition_index", "0.4*renew_share + 0.3*ci_norm + 0.3*low_carbon", "Composite transition score", "Leaderboard"),
        ("renewable_adoption_rate", "5yr rolling mean of share diff", "Smoothed adoption", "Trend lines"),
        ("total_renewable_elec", "sum component renewables", "Stacked chart validation", "Area charts"),
        ("total_fossil_elec", "fossil_electricity", "Fossil total validation", "Area charts"),
    ]
    return pd.DataFrame(features, columns=["feature", "formula", "purpose", "visualization_use_case"])
