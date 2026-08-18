"""Pipeline orchestrator for EnergyShift preprocessing."""

import logging
import sys
from pathlib import Path

from src.aggregation import build_all_aggregations
from src.cleaning import clean_data
from src.column_catalog import build_column_catalog, save_column_catalog, summarize_catalog
from src.config import INTERMEDIATE_DIR, LOG_PATH, PROCESSED_DIR, REPORTS_DIR
from src.feature_engineering import engineer_features
from src.load_data import load_raw_energy_data, save_dataframe
from src.missing_values import apply_missing_value_treatment, build_missing_value_plan
from src.noise_analysis import run_noise_analysis
from src.outliers import run_outlier_analysis
from src.quality_audit import run_quality_audit
from src.reports import (
    build_final_schema,
    generate_data_cleaning_report,
    generate_feature_engineering_report,
    generate_missing_value_report,
    generate_outlier_report,
    generate_summary_report,
)
from src.wrangling import build_filtered_views, build_viz_dataset, get_redundant_columns, to_long_format

ENGINEERED_FEATURES = [
    "entity_type", "decade", "renewable_share_elec", "fossil_share_elec_viz",
    "clean_energy_share_elec", "renewable_to_fossil_ratio", "carbon_per_capita",
    "gdp_per_capita", "energy_intensity", "carbon_intensity_energy",
    "renewable_yoy_growth", "energy_transition_index", "renewable_adoption_rate",
    "total_renewable_elec", "total_fossil_elec",
]


def setup_logging() -> None:
    """Configure pipeline logging."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(LOG_PATH, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def run(phases: str = "all") -> None:
    """Run the full preprocessing pipeline."""
    setup_logging()
    logger = logging.getLogger("pipeline")
    logger.info("Starting EnergyShift preprocessing pipeline")

    INTERMEDIATE_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    raw_cols = list(load_raw_energy_data().columns)

    # Phase 1: Load and catalog
    df = load_raw_energy_data()
    catalog = build_column_catalog(df)
    summary = summarize_catalog(catalog)
    save_column_catalog(catalog, summary)
    save_dataframe(df, INTERMEDIATE_DIR / "01_raw_loaded.csv")

    # Phase 2: Quality audit
    df, audit = run_quality_audit(df)
    save_dataframe(df, INTERMEDIATE_DIR / "02_post_audit.csv")

    # Phase 3: Missing values
    missing_plan = build_missing_value_plan(df)
    df, filled_log = apply_missing_value_treatment(df)
    save_dataframe(df, INTERMEDIATE_DIR / "03_post_missing.csv")

    # Phase 4: Cleaning
    df, cleaning_log = clean_data(df)
    save_dataframe(df, INTERMEDIATE_DIR / "04_post_clean.csv")

    # Phase 5: Noise analysis
    noise_flags = run_noise_analysis(df)

    # Phase 6: Outlier analysis
    outlier_flags = run_outlier_analysis(df)

    # Phase 9: Feature engineering (before wrangling so viz cols exist)
    df = engineer_features(df)
    save_dataframe(df, INTERMEDIATE_DIR / "05_post_features.csv")

    # Phase 7: Wrangling
    redundant = get_redundant_columns(df)
    viz_df = build_viz_dataset(df)
    views = build_filtered_views(viz_df)
    long_df = to_long_format(df)

    # Phase 8: Aggregations
    aggregations = build_all_aggregations(df)

    # Phase 10: Export final datasets
    save_dataframe(df, PROCESSED_DIR / "energy_master_clean.csv")
    save_dataframe(viz_df, PROCESSED_DIR / "energy_viz_ready.csv")
    if "countries" in views:
        save_dataframe(views["countries"], PROCESSED_DIR / "energy_countries_viz.csv")
    if "aggregates" in views:
        save_dataframe(views["aggregates"], PROCESSED_DIR / "energy_aggregates.csv")
    if "world" in views:
        save_dataframe(views["world"], PROCESSED_DIR / "energy_world.csv")
    save_dataframe(long_df, PROCESSED_DIR / "energy_long.csv")

    for name, agg_df in aggregations.items():
        if not agg_df.empty:
            save_dataframe(agg_df, PROCESSED_DIR / f"{name}.csv")

    # Phase 11: Reports
    schema = build_final_schema(raw_cols, list(df.columns), list(viz_df.columns), ENGINEERED_FEATURES)
    schema["final_rows"] = len(df)
    with open(REPORTS_DIR / "final_schema.json", "w", encoding="utf-8") as f:
        import json
        json.dump(schema, f, indent=2)

    generate_data_cleaning_report(cleaning_log)
    generate_missing_value_report(missing_plan, filled_log)
    generate_outlier_report(outlier_flags)
    generate_feature_engineering_report(df)
    generate_summary_report(df, viz_df, schema, audit)

    # Save redundant column list for documentation
    pd_redundant = __import__("pandas").DataFrame({"redundant_column": redundant})
    pd_redundant.to_csv(REPORTS_DIR / "redundant_columns.csv", index=False)

    logger.info("Pipeline complete.")
    logger.info("Master: %d rows x %d cols", len(df), len(df.columns))
    logger.info("Viz-ready: %d rows x %d cols", len(viz_df), len(viz_df.columns))
    logger.info("Noise flags: %d | Outlier flags: %d", len(noise_flags), len(outlier_flags))


if __name__ == "__main__":
    run()
