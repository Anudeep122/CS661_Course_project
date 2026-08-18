"""Phase 2: Dataset quality audit."""

import json
import logging
from pathlib import Path

import matplotlib.pyplot as plt
import missingno as msno
import numpy as np
import pandas as pd
import seaborn as sns

from src.config import (
    CONTINENT_ENTITIES,
    FIGURES_DIR,
    INCOME_GROUP_KEYWORDS,
    POLITICAL_GROUP_ENTITIES,
    REPORTS_DIR,
    WORLD_ENTITIES,
)

logger = logging.getLogger(__name__)


def classify_entity_type(row: pd.Series) -> str:
    """Rule-based entity type classifier."""
    country = row["country"]
    iso = row.get("iso_code")

    if country in WORLD_ENTITIES:
        return "world"
    if country in CONTINENT_ENTITIES:
        return "continent"
    if any(kw in country for kw in INCOME_GROUP_KEYWORDS):
        return "income_group"
    if country in POLITICAL_GROUP_ENTITIES or any(g in country for g in ("OECD", "G20", "EU", "ASEAN", "OPEC", "BRICS", "NATO", "G7")):
        return "political_group"
    if pd.notna(iso) and len(str(iso).strip()) == 3:
        return "country"
    return "region"


def add_entity_type(df: pd.DataFrame) -> pd.DataFrame:
    """Add entity_type column."""
    out = df.copy()
    out["entity_type"] = out.apply(classify_entity_type, axis=1)
    return out


def check_duplicates(df: pd.DataFrame) -> dict:
    """Run duplicate checks."""
    exact_dupes = df.duplicated(keep=False).sum()
    country_year_dupes = df.duplicated(subset=["country", "year"], keep=False).sum()
    country_names = df["country"].nunique()
    iso_dupes = (
        df[df["iso_code"].notna()]
        .groupby("iso_code")["country"]
        .nunique()
        .pipe(lambda s: s[s > 1])
    )
    return {
        "exact_duplicate_rows": int(exact_dupes),
        "duplicate_country_year_rows": int(country_year_dupes),
        "unique_countries": int(country_names),
        "iso_codes_with_multiple_countries": iso_dupes.to_dict(),
    }


def check_time_consistency(df: pd.DataFrame) -> pd.DataFrame:
    """Per-entity time range and gap analysis."""
    records = []
    for country, grp in df.groupby("country"):
        years = sorted(grp["year"].dropna().unique())
        if not years:
            continue
        year_set = set(years)
        dup_years = grp["year"].duplicated().sum()
        expected_span = max(years) - min(years) + 1
        gaps = expected_span - len(years)
        records.append({
            "country": country,
            "entity_type": grp["entity_type"].iloc[0] if "entity_type" in grp.columns else None,
            "year_min": int(min(years)),
            "year_max": int(max(years)),
            "year_count": len(years),
            "duplicate_years": int(dup_years),
            "missing_years_in_span": int(gaps),
        })
    return pd.DataFrame(records)


def completeness_by_decade(df: pd.DataFrame, numeric_cols: list[str] | None = None) -> pd.DataFrame:
    """Coverage heatmap data: non-null % by decade and column."""
    numeric_cols = numeric_cols or [c for c in df.columns if c not in {"country", "iso_code", "entity_type"}]
    tmp = df.copy()
    tmp["decade"] = (tmp["year"] // 10) * 10
    records = []
    for decade, grp in tmp.groupby("decade"):
        for col in numeric_cols:
            if col == "decade":
                continue
            pct = grp[col].notna().mean() * 100
            records.append({"decade": int(decade), "column": col, "non_null_pct": round(pct, 2)})
    return pd.DataFrame(records)


def build_completeness_table(df: pd.DataFrame) -> pd.DataFrame:
    """Feature completeness table for Phase 2."""
    from src.missing_values import recommend_missing_action

    records = []
    for col in df.columns:
        missing = df[col].isna().sum()
        missing_pct = missing / len(df) * 100
        action, reason = recommend_missing_action(col)
        records.append({
            "column": col,
            "missing_values": int(missing),
            "missing_percentage": round(missing_pct, 2),
            "unique_values": int(df[col].nunique(dropna=True)),
            "recommended_action": action,
            "reason": reason,
        })
    return pd.DataFrame(records).sort_values("missing_percentage", ascending=False)


def plot_missing_values(df: pd.DataFrame, output_dir: Path | None = None) -> list[Path]:
    """Generate missing value visualizations."""
    output_dir = output_dir or FIGURES_DIR
    output_dir.mkdir(parents=True, exist_ok=True)
    saved = []

    # Sample for matrix if large
    sample = df.sample(min(2000, len(df)), random_state=42) if len(df) > 2000 else df

    plt.figure(figsize=(14, 8))
    msno.matrix(sample, sparkline=False)
    plt.title("Missing Value Matrix (sampled)")
    p1 = output_dir / "missing_matrix.png"
    plt.savefig(p1, dpi=120, bbox_inches="tight")
    plt.close()
    saved.append(p1)

    plt.figure(figsize=(10, 6))
    msno.bar(df, sort="descending")
    plt.title("Missing Values per Column")
    p2 = output_dir / "missing_bar.png"
    plt.savefig(p2, dpi=120, bbox_inches="tight")
    plt.close()
    saved.append(p2)

    completeness = build_completeness_table(df)
    top30 = completeness.head(30)
    plt.figure(figsize=(12, 8))
    sns.barplot(data=top30, y="column", x="missing_percentage", palette="viridis")
    plt.title("Top 30 Columns by Missing Percentage")
    plt.xlabel("Missing %")
    p3 = output_dir / "missing_pct_top30.png"
    plt.savefig(p3, dpi=120, bbox_inches="tight")
    plt.close()
    saved.append(p3)

    logger.info("Saved %d missing value plots", len(saved))
    return saved


def run_quality_audit(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Full Phase 2 quality audit."""
    df = add_entity_type(df)
    dupes = check_duplicates(df)

    # Remove exact duplicates and country-year duplicates (keep first)
    n_before = len(df)
    df = df.drop_duplicates(subset=["country", "year"], keep="first")
    df = df.drop_duplicates(keep="first")
    dupes["rows_removed"] = n_before - len(df)

    time_report = check_time_consistency(df)
    completeness = build_completeness_table(df)
    decade_coverage = completeness_by_decade(df)

    audit = {
        "duplicates": dupes,
        "row_count": len(df),
        "column_count": len(df.columns),
        "year_range": [int(df["year"].min()), int(df["year"].max())],
        "entity_type_counts": df["entity_type"].value_counts().to_dict(),
        "entities_without_iso": int(df[df["entity_type"] != "country"]["country"].nunique()),
        "unit_consistency": "All energy volumes in TWh/kWh; shares in %; emissions in Mt CO2eq; carbon intensity in gCO2/kWh",
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    completeness.to_csv(REPORTS_DIR / "completeness_table.csv", index=False)
    time_report.to_csv(REPORTS_DIR / "time_consistency.csv", index=False)
    decade_coverage.to_csv(REPORTS_DIR / "decade_coverage.csv", index=False)

    with open(REPORTS_DIR / "quality_audit.json", "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2, default=str)

    plot_missing_values(df)
    logger.info("Quality audit complete: %d rows", len(df))
    return df, audit
