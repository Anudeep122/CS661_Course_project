# Outlier Report

Generated: 2026-06-26T19:21:40.888205

Total flags: **23055**

## Methods

- IQR (1.5x) — global, country-wise, year-wise

- Z-score (|z| > 3) on log-transformed volumes

- Percentile (1st / 99th) for shares


## Decision

All outliers **flagged only**. Genuine historical events preserved.


## Flags by Method

- iqr: 17347
- percentile: 5238
- zscore: 470

## Figures

- `figures/boxplot_energy_per_capita.png`
- `figures/boxplot_fossil_share_energy.png`
- `figures/boxplot_renewables_share_elec.png`
- `figures/hist_carbon_intensity_elec.png`
- `figures/hist_energy_per_capita.png`
- `figures/hist_renewables_share_elec.png`
- `figures/scatter_gdp_energy_renewables.png`