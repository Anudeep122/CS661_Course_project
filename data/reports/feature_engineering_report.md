# Feature Engineering Report

Generated: 2026-06-26T19:21:40.892172

## Engineered Features

| Feature | Formula | Purpose | Visualization Use |
|---------|---------|---------|-------------------|
| decade | floor(year/10)*10 | Decade filter / color grouping | Time slider, facet charts |
| renewable_share_elec | renewables_share_elec | Clearer naming for dashboard | KPI cards, choropleth |
| fossil_share_elec_viz | fossil_share_elec or 100-low_carbon | Fossil dominance view | Dual-axis charts |
| clean_energy_share_elec | low_carbon_share_elec | Transition progress | Progress bars |
| renewable_to_fossil_ratio | renewables_electricity / fossil_electricity | Transition pace | Scatter plots |
| carbon_per_capita | emissions_Mt * 1e6 / population | Emissions burden | Choropleth map |
| gdp_per_capita | gdp / population | Economic development context | Scatter axis |
| energy_intensity | primary_energy / gdp | Efficiency | Bubble chart size |
| carbon_intensity_energy | emissions / primary_energy | Emissions efficiency | Ranking table |
| renewable_yoy_growth | pct_change renewables_electricity | Growth momentum | Bar charts |
| energy_transition_index | 0.4*renew_share + 0.3*ci_norm + 0.3*low_carbon | Composite transition score | Leaderboard |
| renewable_adoption_rate | 5yr rolling mean of share diff | Smoothed adoption | Trend lines |
| total_renewable_elec | sum component renewables | Stacked chart validation | Area charts |
| total_fossil_elec | fossil_electricity | Fossil total validation | Area charts |