"""Phase 5: Noisy data analysis."""

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.config import CORE_METRICS, FIGURES_DIR, FLATLINE_MIN_CONSECUTIVE, KNOWN_EVENTS, REPORTS_DIR

logger = logging.getLogger(__name__)


def _classify_spike(country: str, year: int, col: str, pct_change: float) -> str:
    """Classify flagged spike as genuine event, reporting change, or likely error."""
    if year in KNOWN_EVENTS:
        return "genuine_event"
    if abs(pct_change) > 500:
        return "likely_error"
    if col.startswith(("solar_", "wind_", "renewables_")) and pct_change > 100:
        return "genuine_event"  # technology adoption
    if "nuclear" in col and abs(pct_change) > 50:
        return "genuine_event"
    return "reporting_change"


def detect_yoy_spikes(df: pd.DataFrame, metrics: list[str] | None = None, top_pct: float = 0.01) -> pd.DataFrame:
    """Detect sudden YoY jumps in key variables."""
    metrics = metrics or [m for m in CORE_METRICS if m in df.columns]
    records = []
    for country, grp in df.sort_values(["country", "year"]).groupby("country"):
        for col in metrics:
            if col not in grp.columns:
                continue
            pct = grp[col].pct_change(fill_method=None) * 100
            valid = pct.dropna()
            if valid.empty:
                continue
            threshold = valid.abs().quantile(1 - top_pct)
            spikes = pct[pct.abs() >= threshold]
            for idx, val in spikes.items():
                year = int(grp.loc[idx, "year"])
                records.append({
                    "country": country,
                    "year": year,
                    "column": col,
                    "value": grp.loc[idx, col],
                    "pct_change": round(val, 2),
                    "classification": _classify_spike(country, year, col, val),
                })
    return pd.DataFrame(records)


def detect_flatlines(df: pd.DataFrame, metrics: list[str] | None = None) -> pd.DataFrame:
    """Detect suspicious flatlines (5+ consecutive identical non-null values)."""
    metrics = metrics or [m for m in CORE_METRICS if m in df.columns]
    records = []
    for country, grp in df.sort_values(["country", "year"]).groupby("country"):
        years = grp["year"].values
        for col in metrics:
            if col not in grp.columns:
                continue
            values = grp[col].values
            valid_mask = ~pd.isna(values)
            if valid_mask.sum() < FLATLINE_MIN_CONSECUTIVE:
                continue
            run_len = 1
            for i in range(1, len(values)):
                if valid_mask[i] and valid_mask[i - 1] and values[i] == values[i - 1]:
                    run_len += 1
                else:
                    if run_len >= FLATLINE_MIN_CONSECUTIVE:
                        records.append({
                            "country": country,
                            "column": col,
                            "start_year": int(years[i - run_len]),
                            "run_length": run_len,
                            "value": values[i - 1],
                            "classification": "reporting_change",
                        })
                    run_len = 1 if valid_mask[i] else 0
            if run_len >= FLATLINE_MIN_CONSECUTIVE:
                records.append({
                    "country": country,
                    "column": col,
                    "start_year": int(years[len(values) - run_len]),
                    "run_length": run_len,
                    "value": values[len(values) - run_len],
                    "classification": "reporting_change",
                })
    return pd.DataFrame(records)


def detect_near_constant_entities(df: pd.DataFrame, metrics: list[str] | None = None, cv_threshold: float = 0.01) -> pd.DataFrame:
    """Flag entity-column pairs with near-zero coefficient of variation."""
    metrics = metrics or [m for m in CORE_METRICS if m in df.columns]
    records = []
    for country, grp in df.groupby("country"):
        for col in metrics:
            if col not in grp.columns:
                continue
            s = grp[col].dropna()
            if len(s) < 5 or s.mean() == 0:
                continue
            cv = s.std() / abs(s.mean())
            if cv < cv_threshold:
                records.append({
                    "country": country,
                    "column": col,
                    "cv": round(cv, 6),
                    "mean": round(s.mean(), 4),
                    "classification": "genuine_event",
                })
    return pd.DataFrame(records)


def plot_spike_examples(df: pd.DataFrame, spikes: pd.DataFrame, n: int = 20, output_dir: Path | None = None) -> list[Path]:
    """Plot time series for top flagged spikes."""
    output_dir = output_dir or FIGURES_DIR
    output_dir.mkdir(parents=True, exist_ok=True)
    saved = []
    if spikes.empty:
        return saved

    top = spikes.nlargest(n, "pct_change", keep="first") if "pct_change" in spikes.columns else spikes.head(n)
    for i, row in top.iterrows():
        sub = df[(df["country"] == row["country"])].sort_values("year")
        col = row["column"]
        if col not in sub.columns or sub[col].notna().sum() < 2:
            continue
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot(sub["year"], sub[col], marker="o", markersize=3)
        ax.axvline(row["year"], color="red", linestyle="--", alpha=0.7, label=f"Flagged {row['year']}")
        ax.set_title(f"{row['country']} — {col}")
        ax.set_xlabel("Year")
        ax.legend()
        path = output_dir / f"spike_{i}_{row['country'][:20].replace(' ', '_')}_{col[:20]}.png"
        fig.savefig(path, dpi=100, bbox_inches="tight")
        plt.close(fig)
        saved.append(path)
    return saved


def run_noise_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Run full noise analysis and save results."""
    spikes = detect_yoy_spikes(df)
    flatlines = detect_flatlines(df)
    near_const = detect_near_constant_entities(df)

    spikes["noise_type"] = "yoy_spike"
    flatlines["noise_type"] = "flatline"
    near_const["noise_type"] = "near_constant"

    combined = pd.concat([spikes, flatlines, near_const], ignore_index=True, sort=False)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    combined.to_csv(REPORTS_DIR / "noise_analysis.csv", index=False)
    plot_spike_examples(df, spikes)
    logger.info("Noise analysis: %d flags", len(combined))
    return combined
