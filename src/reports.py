"""Phase 11: Report generation."""

import json
import logging
from datetime import datetime
from pathlib import Path

import pandas as pd

from src.config import FIGURES_DIR, PROCESSED_DIR, REPORTS_DIR

logger = logging.getLogger(__name__)


def _write_md(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def generate_data_cleaning_report(cleaning_log: dict, output_path: Path | None = None) -> Path:
    """Generate data cleaning report."""
    output_path = output_path or REPORTS_DIR / "data_cleaning_report.md"
    lines = [
        "# Data Cleaning Report\n",
        f"Generated: {datetime.now().isoformat()}\n",
        "## Summary\n",
        f"- Total corrections: **{cleaning_log.get('total_corrections', 0)}**\n",
        "## Rules Applied\n",
        "1. Negative absolute energy/emissions set to NaN (except net_elec_imports)\n",
        "2. Negative population/GDP set to NaN\n",
        "3. Share columns outside [0, 100] (+/- 0.5 tolerance) set to NaN\n",
        "4. Zero generation with non-zero shares flagged (not removed)\n",
        "\n## Negative Values Nulled\n",
    ]
    for item in cleaning_log.get("negative_values_nulled", []):
        lines.append(f"- `{item['column']}`: {item['count']} values")
    lines.append("\n## Invalid Shares Nulled\n")
    for item in cleaning_log.get("invalid_shares_nulled", []):
        lines.append(f"- `{item['column']}`: {item['count']} values")
    lines.append(f"\n## Inconsistent Share Rows Flagged: {len(cleaning_log.get('inconsistent_share_rows', []))}\n")
    _write_md(output_path, "\n".join(lines))
    return output_path


def generate_missing_value_report(plan: pd.DataFrame, filled_log: list, output_path: Path | None = None) -> Path:
    """Generate missing value report."""
    output_path = output_path or REPORTS_DIR / "missing_value_report.md"
    treatment_counts = plan["treatment"].value_counts()
    lines = [
        "# Missing Value Report\n",
        f"Generated: {datetime.now().isoformat()}\n",
        "## Principle\n",
        "Default action is **keep missing**. Structural absence is preserved.\n",
        "## Treatment Summary\n",
        "| Treatment | Columns |",
        "|-----------|---------|",
    ]
    for treatment, count in treatment_counts.items():
        lines.append(f"| {treatment} | {count} |")
    lines.append("\n## Imputation Applied\n")
    if filled_log:
        for item in filled_log:
            lines.append(f"- `{item['column']}`: {item['values_filled']} values via {item['method']}")
    else:
        lines.append("- No imputation beyond conditional population/GDP forward-fill")
    lines.append("\n## Figures\n")
    lines.append("- `figures/missing_matrix.png`")
    lines.append("- `figures/missing_bar.png`")
    lines.append("- `figures/missing_pct_top30.png`")
    plan.to_csv(REPORTS_DIR / "missing_value_plan.csv", index=False)
    _write_md(output_path, "\n".join(lines))
    return output_path


def generate_outlier_report(outliers: pd.DataFrame, output_path: Path | None = None) -> Path:
    """Generate outlier report."""
    output_path = output_path or REPORTS_DIR / "outlier_report.md"
    lines = [
        "# Outlier Report\n",
        f"Generated: {datetime.now().isoformat()}\n",
        f"Total flags: **{len(outliers)}**\n",
        "## Methods\n",
        "- IQR (1.5x) — global, country-wise, year-wise\n",
        "- Z-score (|z| > 3) on log-transformed volumes\n",
        "- Percentile (1st / 99th) for shares\n",
        "\n## Decision\n",
        "All outliers **flagged only**. Genuine historical events preserved.\n",
        "\n## Flags by Method\n",
    ]
    if not outliers.empty:
        for method, cnt in outliers["method"].value_counts().items():
            lines.append(f"- {method}: {cnt}")
    lines.append("\n## Figures\n")
    for fig in FIGURES_DIR.glob("boxplot_*.png"):
        lines.append(f"- `figures/{fig.name}`")
    for fig in FIGURES_DIR.glob("hist_*.png"):
        lines.append(f"- `figures/{fig.name}`")
    if (FIGURES_DIR / "scatter_gdp_energy_renewables.png").exists():
        lines.append("- `figures/scatter_gdp_energy_renewables.png`")
    _write_md(output_path, "\n".join(lines))
    return output_path


def generate_feature_engineering_report(fe_df: pd.DataFrame, output_path: Path | None = None) -> Path:
    """Generate feature engineering report."""
    from src.feature_engineering import feature_engineering_report

    output_path = output_path or REPORTS_DIR / "feature_engineering_report.md"
    report_df = feature_engineering_report()
    report_df.to_csv(REPORTS_DIR / "feature_definitions.csv", index=False)
    lines = [
        "# Feature Engineering Report\n",
        f"Generated: {datetime.now().isoformat()}\n",
        "## Engineered Features\n",
        "| Feature | Formula | Purpose | Visualization Use |",
        "|---------|---------|---------|-------------------|",
    ]
    for _, row in report_df.iterrows():
        lines.append(f"| {row['feature']} | {row['formula']} | {row['purpose']} | {row['visualization_use_case']} |")
    _write_md(output_path, "\n".join(lines))
    return output_path


def generate_summary_report(
    df_master: pd.DataFrame,
    df_viz: pd.DataFrame,
    schema: dict,
    audit: dict,
    output_path: Path | None = None,
) -> Path:
    """Generate executive summary report."""
    output_path = output_path or REPORTS_DIR / "summary_report.md"
    lines = [
        "# EnergyShift Preprocessing Summary Report\n",
        f"Generated: {datetime.now().isoformat()}\n",
        "## Project\n",
        "EnergyShift: Visual Analytics of Global Energy Transition Pathways\n",
        "## Dataset\n",
        "- Source: Our World in Data Energy Dataset\n",
        f"- Final rows: **{len(df_master):,}**\n",
        f"- Master columns: **{len(df_master.columns)}**\n",
        f"- Viz-ready columns: **{len(df_viz.columns)}**\n",
        f"- Year range: **{audit.get('year_range', ['N/A'])[0]}–{audit.get('year_range', ['N/A', 'N/A'])[1]}**\n",
        "## Entity Types\n",
    ]
    for et, cnt in audit.get("entity_type_counts", {}).items():
        lines.append(f"- {et}: {cnt:,} rows")
    lines.append("\n## Outputs\n")
    for f in sorted(PROCESSED_DIR.glob("*.csv")):
        lines.append(f"- `processed/{f.name}`")
    lines.append("\n## Reports\n")
    for f in sorted(REPORTS_DIR.glob("*.md")):
        lines.append(f"- `reports/{f.name}`")
    lines.append("\n## Schema Summary\n")
    lines.append(f"- Retained: {len(schema.get('retained', []))} columns")
    lines.append(f"- Removed from viz: {len(schema.get('removed_from_viz', []))} columns")
    lines.append(f"- Engineered: {len(schema.get('engineered', []))} columns")
    lines.append(f"- Untouched: {len(schema.get('untouched', []))} columns")
    _write_md(output_path, "\n".join(lines))
    return output_path


def build_final_schema(raw_cols: list[str], master_cols: list[str], viz_cols: list[str], engineered: list[str]) -> dict:
    """Build final schema documentation."""
    removed_from_viz = [c for c in master_cols if c not in viz_cols]
    untouched = [c for c in raw_cols if c in master_cols and c not in engineered]
    schema = {
        "retained": master_cols,
        "removed_from_viz": removed_from_viz,
        "engineered": engineered,
        "untouched": untouched,
        "final_rows": None,
        "final_columns_master": len(master_cols),
        "final_columns_viz": len(viz_cols),
        "memory_optimization": [
            "float32 for numeric viz columns",
            "category dtype for country, iso_code, entity_type",
            "optional parquet export for long-format table",
        ],
    }
    with open(REPORTS_DIR / "final_schema.json", "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2)
    return schema
