"""Configuration paths, thresholds, and column group definitions."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Data paths
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "owid-energy-data.csv"
CODEBOOK_PATH = PROJECT_ROOT / "data" / "reference" / "owid-energy-codebook.csv"
INTERMEDIATE_DIR = PROJECT_ROOT / "data" / "intermediate"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "data" / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
LOG_PATH = REPORTS_DIR / "pipeline.log"

# Entity classification lists (OWID standard aggregates)
WORLD_ENTITIES = {"World"}
CONTINENT_ENTITIES = {
    "Africa",
    "Asia",
    "Europe",
    "North America",
    "South America",
    "Oceania",
    "Antarctica",
}
INCOME_GROUP_KEYWORDS = ("income", "Income")
POLITICAL_GROUP_ENTITIES = {
    "OECD",
    "G20",
    "European Union (27)",
    "European Union",
    "EU",
    "ASEAN",
    "OPEC",
    "BRICS",
    "NATO",
    "G7",
    "Non-OECD",
    "OPEC+",
}

# Cleaning thresholds
SHARE_MIN = 0.0
SHARE_MAX = 100.0
SHARE_TOLERANCE = 0.5
EXTREME_CHANGE_PCT = 500.0
FLATLINE_MIN_CONSECUTIVE = 5
POPULATION_GDP_FFILL_MAX_GAP = 2

# Outlier detection
IQR_MULTIPLIER = 1.5
ZSCORE_THRESHOLD = 3.0
PERCENTILE_LOW = 1.0
PERCENTILE_HIGH = 99.0

# Columns allowed to be negative
NEGATIVE_ALLOWED_COLS = {"net_elec_imports", "net_elec_imports_share_demand"}

# Core metrics for outlier / noise analysis
CORE_METRICS = [
    "primary_energy_consumption",
    "renewables_share_elec",
    "fossil_share_energy",
    "greenhouse_gas_emissions",
    "carbon_intensity_elec",
    "solar_electricity",
    "wind_electricity",
    "electricity_generation",
    "renewables_electricity",
    "fossil_electricity",
    "low_carbon_share_elec",
    "energy_per_capita",
]

# Electricity generation sources for long-format reshaping
ELECTRICITY_SOURCES = [
    "coal",
    "gas",
    "oil",
    "nuclear",
    "hydro",
    "solar",
    "wind",
    "biofuel",
    "other_renewable",
]

# Visualization-ready column set (~55 columns)
VIZ_CORE_COLUMNS = [
    "country",
    "year",
    "iso_code",
    "entity_type",
    "population",
    "gdp",
    "primary_energy_consumption",
    "energy_per_capita",
    "energy_per_gdp",
    "electricity_generation",
    "electricity_demand",
    "per_capita_electricity",
    "electricity_share_energy",
    "carbon_intensity_elec",
    "greenhouse_gas_emissions",
    "net_elec_imports",
    "net_elec_imports_share_demand",
    "fossil_fuel_consumption",
    "fossil_electricity",
    "fossil_share_elec",
    "fossil_share_energy",
    "coal_electricity",
    "coal_share_elec",
    "coal_consumption",
    "gas_electricity",
    "gas_share_elec",
    "gas_consumption",
    "oil_electricity",
    "oil_share_elec",
    "oil_consumption",
    "nuclear_electricity",
    "nuclear_share_elec",
    "hydro_electricity",
    "hydro_share_elec",
    "solar_electricity",
    "solar_share_elec",
    "wind_electricity",
    "wind_share_elec",
    "biofuel_electricity",
    "biofuel_share_elec",
    "renewables_electricity",
    "renewables_share_elec",
    "renewables_share_energy",
    "renewables_consumption",
    "low_carbon_electricity",
    "low_carbon_share_elec",
    "low_carbon_share_energy",
    "renewable_share_elec",
    "fossil_share_elec_viz",
    "clean_energy_share_elec",
    "renewable_to_fossil_ratio",
    "carbon_per_capita",
    "gdp_per_capita",
    "energy_intensity",
    "carbon_intensity_energy",
    "renewable_yoy_growth",
    "energy_transition_index",
    "renewable_adoption_rate",
    "total_renewable_elec",
    "decade",
]

# Known historical events for noise classification
KNOWN_EVENTS = {
    1973: "1973 oil crisis",
    1979: "1979 oil crisis",
    1986: "Chernobyl nuclear accident",
    2011: "Fukushima nuclear phase-out",
    2020: "COVID-19 demand shock",
    2022: "Energy crisis / Ukraine war",
}

# Percentage / per-capita / growth column patterns
PCT_SUFFIXES = ("_share_elec", "_share_energy", "_share_demand", "_change_pct")
PER_CAPITA_PATTERNS = ("_per_capita", "_energy_per_capita", "energy_per_gdp", "per_capita_electricity")
GROWTH_PATTERNS = ("_change_pct", "_change_twh")

# ---------------------------------------------------------------------------
# Dash app (Section 4 visualizations)
# ---------------------------------------------------------------------------

# Single source of truth for every visualization tab (4.1-4.7).
# Countries only, valid iso_code, plus the OWID-official `continent` column.
VIZ_APP_DATA_PATH = PROCESSED_DIR / "energy_countries_viz_final.csv"

# Primary metric for renewable-adoption coloring across the app.
# renewables_share_elec has ~96% coverage vs. ~36% for renewables_share_energy,
# so it's the default everywhere a single "renewable share" number is shown.
RENEWABLE_METRIC = "renewables_share_elec"

# Shared color scale for renewable share (low -> high), used on the choropleth
# (4.1), the energy-mix view (4.2), and the transition heatmap (4.6) so the
# same color always means the same thing across tabs.
RENEWABLE_COLOR_SCALE = "RdYlGn"  # red (low renewable) -> green (high renewable)

# Fixed per-source colors, reused in every energy-mix chart across tabs.
ENERGY_SOURCE_COLORS = {
    "coal": "#4d4d4d",
    "oil": "#8c564b",
    "gas": "#e377c2",
    "nuclear": "#9467bd",
    "hydro": "#1f77b4",
    "solar": "#f1c40f",
    "wind": "#2ecc71",
    "biofuel": "#a3e635",
}

# The six OWID continents, in a fixed display order used across dropdowns.
CONTINENT_ORDER = [
    "Africa",
    "Asia",
    "Europe",
    "North America",
    "South America",
    "Oceania",
]

DEFAULT_MAP_YEAR = 2023
