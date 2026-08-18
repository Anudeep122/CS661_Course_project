"""Phase 6: Outlier analysis."""

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

from src.config import (
    CORE_METRICS,
    FIGURES_DIR,
    IQR_MULTIPLIER,
    PERCENTILE_HIGH,
    PERCENTILE_LOW,
    ZSCORE_THRESHOLD,
)

logger = logging.getLogger(__name__)


def _iqr_outliers(series: pd.Series, multiplier: float = IQR_MULTIPLIER) -> pd.Series:
    q1, q3 = series.quantile(0.25), series.quantile(0.75)
    iqr = q3 - q1
    lower, upper = q1 - multiplier * iqr, q3 + multiplier * iqr
    return (series < lower) | (series > upper)


def _zscore_outliers(series: pd.Series, threshold: float = ZSCORE_THRESHOLD) -> pd.Series:
    positive = series[series > 0]
    if len(positive) < 10:
        return pd.Series(False, index=series.index)
    log_vals = np.log1p(positive)
    z = np.abs(stats.zscore(log_vals, nan_policy="omit"))
    mask = pd.Series(False, index=series.index)
    mask.loc[positive.index] = z > threshold
    return mask


def _percentile_outliers(series: pd.Series, low: float = PERCENTILE_LOW, high: float = PERCENTILE_HIGH) -> pd.Series:
    lo, hi = series.quantile(low / 100), series.quantile(high / 100)
    return (series < lo) | (series > hi)


def detect_outliers(
    df: pd.DataFrame,
    metrics: list[str] | None = None,
    scope: str = "global",
) -> pd.DataFrame:
    """Detect outliers globally, country-wise, or year-wise."""
    metrics = metrics or [m for m in CORE_METRICS if m in df.columns]
    records = []

    for col in metrics:
        if col not in df.columns:
            continue

        if scope == "global":
            s = df[col].dropna()
            for method, mask_fn in [
                ("iqr", lambda x: _iqr_outliers(x)),
                ("zscore", lambda x: _zscore_outliers(x)),
                ("percentile", lambda x: _percentile_outliers(x)),
            ]:
                outlier_mask = mask_fn(s)
                for idx in s.index[outlier_mask]:
                    records.append({
                        "scope": scope,
                        "country": df.at[idx, "country"],
                        "year": int(df.at[idx, "year"]),
                        "column": col,
                        "value": df.at[idx, col],
                        "method": method,
                        "interpretation": "flag_only",
                    })

        elif scope == "country":
            for country, grp in df.groupby("country"):
                s = grp[col].dropna()
                if len(s) < 10:
                    continue
                for method, mask_fn in [("iqr", _iqr_outliers), ("percentile", _percentile_outliers)]:
                    outlier_mask = mask_fn(s)
                    for idx in s.index[outlier_mask]:
                        records.append({
                            "scope": scope,
                            "country": country,
                            "year": int(df.at[idx, "year"]),
                            "column": col,
                            "value": df.at[idx, col],
                            "method": method,
                            "interpretation": "flag_only",
                        })

        elif scope == "year":
            for year, grp in df.groupby("year"):
                s = grp[col].dropna()
                if len(s) < 10:
                    continue
                outlier_mask = _iqr_outliers(s)
                for idx in s.index[outlier_mask]:
                    records.append({
                        "scope": scope,
                        "country": df.at[idx, "country"],
                        "year": int(year),
                        "column": col,
                        "value": df.at[idx, col],
                        "method": "iqr",
                        "interpretation": "flag_only",
                    })

    return pd.DataFrame(records)


def plot_outlier_visualizations(df: pd.DataFrame, output_dir: Path | None = None) -> list[Path]:
    """Generate boxplots, histograms, and scatter plots."""
    output_dir = output_dir or FIGURES_DIR
    output_dir.mkdir(parents=True, exist_ok=True)
    saved = []

    country_df = df[df["entity_type"] == "country"] if "entity_type" in df.columns else df
    if "decade" not in country_df.columns:
        country_df = country_df.copy()
        country_df["decade"] = (country_df["year"] // 10) * 10

    # Boxplots by decade for key metrics
    for col in ["renewables_share_elec", "fossil_share_energy", "energy_per_capita"]:
        if col not in country_df.columns:
            continue
        sub = country_df[country_df["year"] >= 1965].dropna(subset=[col]).copy()
        if sub.empty:
            continue
        sub["decade"] = sub["decade"].astype(int)
        plt.figure(figsize=(12, 5))
        sns.boxplot(data=sub, x="decade", y=col)
        plt.title(f"{col} by Decade")
        plt.xticks(rotation=45)
        p = output_dir / f"boxplot_{col}.png"
        plt.savefig(p, dpi=120, bbox_inches="tight")
        plt.close()
        saved.append(p)

    # Histograms
    for col in ["renewables_share_elec", "energy_per_capita", "carbon_intensity_elec"]:
        if col not in country_df.columns:
            continue
        sub = country_df[col].dropna()
        if sub.empty:
            continue
        plt.figure(figsize=(8, 5))
        sns.histplot(sub, bins=50, kde=True)
        plt.title(f"Distribution: {col}")
        p = output_dir / f"hist_{col}.png"
        plt.savefig(p, dpi=120, bbox_inches="tight")
        plt.close()
        saved.append(p)

    # Scatter: GDP vs energy_per_capita
    if all(c in country_df.columns for c in ["gdp", "energy_per_capita", "renewables_share_elec"]):
        sub = country_df[country_df["year"] >= 2000].dropna(
            subset=["gdp", "energy_per_capita", "renewables_share_elec"]
        )
        if not sub.empty:
            plt.figure(figsize=(10, 6))
            sc = plt.scatter(
                sub["gdp"],
                sub["energy_per_capita"],
                c=sub["renewables_share_elec"],
                cmap="viridis",
                alpha=0.5,
                s=15,
            )
            plt.colorbar(sc, label="Renewables Share Elec %")
            plt.xscale("log")
            plt.xlabel("GDP (international-$)")
            plt.ylabel("Energy per Capita (kWh)")
            plt.title("GDP vs Energy per Capita (colored by renewable share)")
            p = output_dir / "scatter_gdp_energy_renewables.png"
            plt.savefig(p, dpi=120, bbox_inches="tight")
            plt.close()
            saved.append(p)

    logger.info("Saved %d outlier visualizations", len(saved))
    return saved


def run_outlier_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Run outlier detection across all scopes."""
    from src.config import REPORTS_DIR

    frames = []
    for scope in ["global", "country", "year"]:
        frames.append(detect_outliers(df, scope=scope))
    combined = pd.concat(frames, ignore_index=True)
    combined = combined.drop_duplicates(subset=["country", "year", "column", "method"], keep="first")
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    combined.to_csv(REPORTS_DIR / "outlier_flags.csv", index=False)
    plot_outlier_visualizations(df)
    logger.info("Outlier analysis: %d flags", len(combined))
    return combined
