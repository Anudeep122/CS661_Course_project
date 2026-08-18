"""
add_region_mapping.py

Adds a `continent` column to energy_countries_viz.csv, needed for Section
4.3 / 4.4 (Gapminder-style scatter plots where bubble color = geographic
region).

Primary source: OWID's own official region definitions
    (data/reference/owid_continents.csv — downloaded from
    https://ourworldindata.org/grapher/continents-according-to-our-world-in-data)
    This matches the exact continent scheme OWID uses elsewhere in this
    dataset (Africa / Asia / Europe / North America / South America / Oceania),
    which is why it's preferred over a generic library like country_converter.

Fallback: country_converter, for any iso_code OWID's list doesn't cover.

Input : data/processed/energy_countries_viz.csv
        data/reference/owid_continents.csv
Output: data/processed/energy_countries_viz_final.csv

Run from the project root (folder containing `data/`):
    python src/add_region_mapping.py
"""

import pandas as pd
import country_converter as coco

IN_PATH = "data/processed/energy_countries_viz.csv"
OWID_REGIONS_PATH = "data/reference/owid_continents.csv"
OUT_PATH = "data/processed/energy_countries_viz_final.csv"


def load_owid_lookup() -> pd.DataFrame:
    owid = pd.read_csv(
        OWID_REGIONS_PATH, header=None, names=["owid_name", "iso_code", "continent"]
    )
    return owid[["iso_code", "continent"]].drop_duplicates("iso_code")


def fallback_lookup(missing_isos: list[str]) -> pd.DataFrame:
    """For any iso_code not in OWID's list, fall back to country_converter."""
    if not missing_isos:
        return pd.DataFrame(columns=["iso_code", "continent"])
    cc = coco.CountryConverter()
    continents = cc.convert(names=missing_isos, src="ISO3", to="continent", not_found=None)
    # country_converter merges North/South America into "America" -- not used
    # by OWID, so anything falling back here should be checked manually.
    return pd.DataFrame({"iso_code": missing_isos, "continent": continents})


def main():
    df = pd.read_csv(IN_PATH)
    owid_lookup = load_owid_lookup()

    merged = df.merge(owid_lookup, on="iso_code", how="left")

    still_missing = merged.loc[merged["continent"].isna(), "iso_code"].dropna().unique().tolist()
    if still_missing:
        print(f"{len(still_missing)} iso_code(s) not in OWID list, using country_converter fallback: {still_missing}")
        fb = fallback_lookup(still_missing)
        merged = merged.merge(fb, on="iso_code", how="left", suffixes=("", "_fb"))
        merged["continent"] = merged["continent"].fillna(merged["continent_fb"])
        merged = merged.drop(columns=["continent_fb"])

    unresolved = merged.loc[merged["continent"].isna(), "iso_code"].dropna().unique().tolist()
    if unresolved:
        print(f"WARNING: still unresolved after fallback: {unresolved}")
        print("Add these manually to data/reference/owid_continents.csv")

    merged.to_csv(OUT_PATH, index=False)

    print(f"\nSaved: {OUT_PATH}")
    print(f"Rows: {len(merged)}")
    print(f"Countries with continent assigned: {merged['continent'].notna().sum()} / {len(merged)}")
    print()
    print("Continent breakdown (unique countries):")
    print(merged.drop_duplicates("iso_code")["continent"].value_counts(dropna=False))


if __name__ == "__main__":
    main()
