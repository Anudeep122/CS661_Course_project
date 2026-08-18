"""Phase 1: Column catalog and dataset understanding."""

import logging
from pathlib import Path

import pandas as pd

from src.config import (
    GROWTH_PATTERNS,
    PCT_SUFFIXES,
    PER_CAPITA_PATTERNS,
    REPORTS_DIR,
)
from src.load_data import load_codebook

logger = logging.getLogger(__name__)

# Logical category mapping by column name patterns
CATEGORY_RULES = [
    ("Country Information", ["country", "iso_code"]),
    ("Geographic Information", ["year"]),
    ("Economic Indicators", ["gdp", "energy_per_gdp"]),
    ("Population", ["population"]),
    ("Energy Consumption", ["primary_energy_consumption", "energy_per_capita", "energy_cons_change"]),
    ("Electricity Generation", [
        "electricity_generation", "electricity_demand", "per_capita_electricity",
        "electricity_share_energy", "net_elec_imports",
    ]),
    ("Carbon Emissions", ["greenhouse_gas_emissions", "carbon_intensity_elec"]),
    ("Fossil Fuels", ["fossil_"]),
    ("Coal", ["coal_"]),
    ("Oil", ["oil_"]),
    ("Gas", ["gas_"]),
    ("Nuclear", ["nuclear_"]),
    ("Solar", ["solar_"]),
    ("Wind", ["wind_"]),
    ("Hydro", ["hydro_"]),
    ("Bioenergy", ["biofuel_"]),
    ("Renewable Energy", ["renewables_"]),
    ("Other Renewables", ["other_renewable"]),
    ("Low-Carbon Energy", ["low_carbon_"]),
]


def _classify_column(col: str) -> str:
    """Assign logical category based on column name."""
    for category, patterns in CATEGORY_RULES:
        if col in patterns or any(col.startswith(p) or p in col for p in patterns if p.endswith("_")):
            if col in patterns:
                return category
            if any(col.startswith(p) for p in patterns if p.endswith("_")):
                return category
    if any(col.endswith(s) for s in PCT_SUFFIXES):
        return "Percentage Indicators"
    if any(p in col for p in PER_CAPITA_PATTERNS):
        return "Per Capita Indicators"
    if any(p in col for p in GROWTH_PATTERNS):
        return "Growth Indicators"
    return "Derived Variables"


def _metric_type(col: str) -> str:
    """Classify metric type."""
    if col in {"country", "year", "iso_code"}:
        return "identifier"
    if any(col.endswith(s) for s in PCT_SUFFIXES):
        return "percentage"
    if any(p in col for p in PER_CAPITA_PATTERNS):
        return "per_capita"
    if "_change_pct" in col:
        return "growth_pct"
    if "_change_twh" in col:
        return "growth_absolute"
    if "_production" in col:
        return "production"
    if "_consumption" in col or col == "primary_energy_consumption":
        return "consumption"
    if "_electricity" in col or col == "electricity_generation":
        return "electricity_generation"
    if "_share_" in col:
        return "share"
    if col in {"population", "gdp"}:
        return "economic"
    if "emissions" in col or "carbon" in col:
        return "emissions"
    return "other"


def _relevance(col: str, category: str) -> str:
    """EnergyShift dashboard relevance."""
    core = {
        "country", "year", "iso_code", "population", "gdp",
        "primary_energy_consumption", "energy_per_capita", "energy_per_gdp",
        "electricity_generation", "electricity_demand", "per_capita_electricity",
        "carbon_intensity_elec", "greenhouse_gas_emissions",
        "fossil_electricity", "fossil_share_elec", "fossil_share_energy",
        "renewables_electricity", "renewables_share_elec", "renewables_share_energy",
        "low_carbon_electricity", "low_carbon_share_elec", "low_carbon_share_energy",
        "coal_electricity", "gas_electricity", "oil_electricity",
        "nuclear_electricity", "hydro_electricity", "solar_electricity", "wind_electricity",
        "biofuel_electricity", "net_elec_imports",
    }
    redundant_patterns = ("_change_twh", "_prod_change", "_cons_change_twh")
    if col in core:
        return "core"
    if any(p in col for p in redundant_patterns):
        return "redundant"
    if "_per_capita" in col and col.replace("_per_capita", "_electricity") in core:
        return "supporting"
    if "_change_pct" in col:
        return "supporting"
    if category in {"Coal", "Oil", "Gas", "Solar", "Wind", "Hydro", "Nuclear", "Bioenergy"}:
        return "supporting"
    return "supporting"


def _is_derived(col: str, description: str) -> bool:
    """Heuristic: per-capita and share columns are derived."""
    if any(p in col for p in PER_CAPITA_PATTERNS + ("_share_", "_change_")):
        return True
    if "per " in description.lower() or "share" in description.lower():
        return True
    return False


def build_column_catalog(df: pd.DataFrame, codebook: pd.DataFrame | None = None) -> pd.DataFrame:
    """Build comprehensive column catalog merging codebook and computed stats."""
    if codebook is None:
        codebook = load_codebook()

    codebook_map = codebook.set_index("column").to_dict("index") if "column" in codebook.columns else {}

    records = []
    for col in df.columns:
        meta = codebook_map.get(col, {})
        title = meta.get("title", col)
        description = meta.get("description", "")
        unit = meta.get("unit", "")
        category = _classify_column(col)
        metric_type = _metric_type(col)
        is_id = col in {"country", "year", "iso_code"}
        dtype = str(df[col].dtype)
        non_null = df[col].notna().sum()
        missing_pct = (1 - non_null / len(df)) * 100 if len(df) else 0
        nunique = df[col].nunique(dropna=True)

        if is_id or df[col].dtype == object or str(df[col].dtype) == "string":
            val_min, val_max = None, None
            var_type = "identifier" if is_id else "categorical"
        else:
            val_min = df[col].min()
            val_max = df[col].max()
            var_type = "continuous"

        records.append({
            "column": col,
            "title": title,
            "description": description,
            "unit": unit,
            "category": category,
            "dtype": dtype,
            "variable_type": var_type,
            "metric_type": metric_type,
            "value_min": val_min,
            "value_max": val_max,
            "missing_count": len(df) - non_null,
            "missing_pct": round(missing_pct, 2),
            "unique_values": nunique,
            "is_yearly": True,
            "is_cumulative": False,
            "is_derived": _is_derived(col, str(description)),
            "energyshift_relevance": _relevance(col, category),
        })

    catalog = pd.DataFrame(records)
    logger.info("Built column catalog for %d columns", len(catalog))
    return catalog


def summarize_catalog(catalog: pd.DataFrame) -> dict:
    """Summary counts for Phase 1 report."""
    return {
        "total_columns": len(catalog),
        "numeric_columns": (catalog["variable_type"] == "continuous").sum(),
        "categorical_columns": (catalog["variable_type"] == "categorical").sum(),
        "identifier_columns": (catalog["variable_type"] == "identifier").sum(),
        "percentage_columns": catalog["column"].str.contains("_share_|_change_pct|share_demand").sum(),
        "per_capita_columns": catalog["column"].str.contains("_per_capita|per_capita|energy_per_gdp").sum(),
        "growth_columns": catalog["column"].str.contains("_change_").sum(),
        "core_columns": (catalog["energyshift_relevance"] == "core").sum(),
        "redundant_columns": (catalog["energyshift_relevance"] == "redundant").sum(),
    }


def save_column_catalog(catalog: pd.DataFrame, summary: dict, output_dir: Path | None = None) -> Path:
    """Save catalog CSV and markdown summary."""
    output_dir = output_dir or REPORTS_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    csv_path = output_dir / "column_catalog.csv"
    catalog.to_csv(csv_path, index=False)

    md_path = output_dir / "column_catalog_summary.md"
    lines = [
        "# Phase 1: Column Catalog Summary\n",
        "## Summary Counts\n",
        "| Metric | Count |",
        "|--------|-------|",
    ]
    for k, v in summary.items():
        lines.append(f"| {k.replace('_', ' ').title()} | {v} |")
    lines.append("\n## Category Breakdown\n")
    cat_counts = catalog.groupby("category").size().sort_values(ascending=False)
    lines.append("| Category | Columns |")
    lines.append("|----------|---------|")
    for cat, cnt in cat_counts.items():
        lines.append(f"| {cat} | {cnt} |")
    md_path.write_text("\n".join(lines), encoding="utf-8")

    logger.info("Saved column catalog to %s", csv_path)
    return csv_path
