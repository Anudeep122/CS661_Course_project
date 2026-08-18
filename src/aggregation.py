"""Phase 8: Aggregation tables for dashboard performance."""

import logging

import pandas as pd

logger = logging.getLogger(__name__)


def _decade_bin(year: int) -> str:
    """Assign decade label."""
    d = (year // 10) * 10
    return f"{d}s"


def agg_by_country(df: pd.DataFrame) -> pd.DataFrame:
    """Country-wise summary statistics."""
    country_df = df[df["entity_type"] == "country"] if "entity_type" in df.columns else df
    agg_cols = {
        "renewables_share_elec": ["mean", "max", "last"],
        "electricity_generation": ["mean", "max", "last"],
        "greenhouse_gas_emissions": ["mean", "max", "last"],
        "primary_energy_consumption": ["mean", "last"],
        "carbon_intensity_elec": ["mean", "last"],
    }
    existing = {k: v for k, v in agg_cols.items() if k in country_df.columns}
    if not existing:
        return pd.DataFrame()

    result = country_df.sort_values("year").groupby("country").agg(existing)
    result.columns = ["_".join(col).strip() for col in result.columns.values]
    result = result.reset_index()
    if "iso_code" in country_df.columns:
        iso_map = country_df.groupby("country")["iso_code"].first()
        result["iso_code"] = result["country"].map(iso_map)
    return result


def agg_by_decade(df: pd.DataFrame) -> pd.DataFrame:
    """Country x decade aggregations."""
    tmp = df.copy()
    tmp["decade_label"] = tmp["year"].apply(_decade_bin)
    country_df = tmp[tmp["entity_type"] == "country"] if "entity_type" in tmp.columns else tmp

    metrics = [c for c in [
        "renewables_share_elec", "fossil_share_energy", "low_carbon_share_elec",
        "electricity_generation", "renewables_electricity", "fossil_electricity",
        "greenhouse_gas_emissions", "primary_energy_consumption",
    ] if c in country_df.columns]

    if not metrics:
        return pd.DataFrame()

    agg_dict = {m: "mean" for m in metrics if "share" in m or "intensity" in m}
    for m in metrics:
        if m not in agg_dict:
            agg_dict[m] = "sum"

    result = country_df.groupby(["country", "decade_label", "decade"] if "decade" in country_df.columns else ["country", "decade_label"]).agg(agg_dict).reset_index()
    return result


def agg_by_year_global(df: pd.DataFrame) -> pd.DataFrame:
    """World entity timeline."""
    world = df[df["entity_type"] == "world"] if "entity_type" in df.columns else df[df["country"] == "World"]
    if world.empty:
        return pd.DataFrame()
    core = [c for c in [
        "year", "primary_energy_consumption", "electricity_generation",
        "renewables_share_elec", "fossil_share_energy", "low_carbon_share_elec",
        "greenhouse_gas_emissions", "carbon_intensity_elec", "energy_per_capita",
        "renewables_electricity", "fossil_electricity", "solar_electricity", "wind_electricity",
    ] if c in world.columns]
    return world[core].sort_values("year")


def agg_by_entity_type(df: pd.DataFrame) -> pd.DataFrame:
    """Median shares by entity type and year."""
    if "entity_type" not in df.columns:
        return pd.DataFrame()
    metrics = [c for c in ["renewables_share_elec", "fossil_share_energy", "low_carbon_share_elec"] if c in df.columns]
    if not metrics:
        return pd.DataFrame()
    return df.groupby(["entity_type", "year"])[metrics].median().reset_index()


def agg_energy_mix(df: pd.DataFrame) -> pd.DataFrame:
    """Stacked source TWh by country and year."""
    sources = ["coal", "gas", "oil", "nuclear", "hydro", "solar", "wind", "biofuel", "other_renewable"]
    cols = [f"{s}_electricity" for s in sources if f"{s}_electricity" in df.columns]
    if not cols:
        return pd.DataFrame()
    base = ["country", "year", "entity_type"] if "entity_type" in df.columns else ["country", "year"]
    base = [c for c in base if c in df.columns]
    return df[base + cols].copy()


def agg_renewable_fossil(df: pd.DataFrame) -> pd.DataFrame:
    """Renewable vs fossil totals for transition scatter."""
    cols = ["country", "year"]
    if "entity_type" in df.columns:
        cols.append("entity_type")
    for c in ["renewables_electricity", "fossil_electricity", "renewables_share_elec", "fossil_share_elec"]:
        if c in df.columns:
            cols.append(c)
    if "renewable_to_fossil_ratio" in df.columns:
        cols.append("renewable_to_fossil_ratio")
    return df[[c for c in cols if c in df.columns]].copy()


def build_all_aggregations(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Build all aggregation tables."""
    return {
        "agg_by_country": agg_by_country(df),
        "agg_by_decade": agg_by_decade(df),
        "agg_by_year_global": agg_by_year_global(df),
        "agg_by_entity_type": agg_by_entity_type(df),
        "agg_energy_mix": agg_energy_mix(df),
        "agg_renewable_fossil": agg_renewable_fossil(df),
    }
