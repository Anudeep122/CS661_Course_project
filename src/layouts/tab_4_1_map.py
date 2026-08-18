"""Layout for Section 4.1: Global Renewable Energy Adoption Map.

Interactive choropleth (renewable share of electricity, colored per country)
with a globe/flat projection toggle, a year slider with play/pause, and a
country-detail panel (stat cards + energy-mix donut + renewable split) that
populates when the user clicks a country on the map.
"""

from dash import dcc, html
import dash_bootstrap_components as dbc

from src import config

MAP_MIN_YEAR = 1985
MAP_MAX_YEAR = 2025


def make_year_marks(years: list[int]) -> dict:
    """Sparse slider marks (every 5 years) so the slider isn't cluttered."""
    return {int(y): str(y) for y in years if y % 5 == 0}


def make_tab_4_1(years: list[int]) -> html.Div:
    map_years = [y for y in years if MAP_MIN_YEAR <= y <= MAP_MAX_YEAR]
    min_year = min(map_years) if map_years else MAP_MIN_YEAR
    max_year = max(map_years) if map_years else MAP_MAX_YEAR

    default_year = (
        config.DEFAULT_MAP_YEAR
        if config.DEFAULT_MAP_YEAR in map_years
        else max_year
    )

    return html.Div(
        dbc.Container(
            [
                html.H3("Global Renewable Energy Adoption Map", className="mt-0",style={"fontSize": "1.4rem"}),
                html.P(
                    "Renewable share of electricity generation by country. "
                    "Select a year (or hit Play), then click any country for its detailed energy mix.",
                    className="text-muted mb-2",
                ),

                # --- Controls row: projection toggle + play button + slider ---
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                html.Label("Map View", style={"fontWeight": "600"}),
                                dbc.RadioItems(
                                    id="map-projection-toggle",
                                    options=[
                                        {"label": "Globe", "value": "orthographic"},
                                        {"label": "Flat", "value": "natural earth"},
                                    ],
                                    value="orthographic",
                                    inline=True,
                                    className="mt-2",
                                ),
                            ],
                            width=12,
                            lg=3,
                            className="mb-3",
                        ),
                        dbc.Col(
                            [
                                html.Label("Year", style={"fontWeight": "600"}),
                                html.Div(
                                    [
                                        dbc.Button(
                                            "▶  Play",
                                            id="map-play-button",
                                            color="success",
                                            size="sm",
                                            style={"marginRight": "1rem", "minWidth": "90px", "flexShrink": "0"},
                                        ),
                                        html.Div(
                                            dcc.Slider(
                                                id="map-year-slider",
                                                min=min_year,
                                                max=max_year,
                                                step=1,
                                                value=default_year,
                                                marks=make_year_marks(map_years),
                                                tooltip={"placement": "bottom", "always_visible": True},
                                            ),
                                            style={"flex": "1"},
                                        ),
                                    ],
                                    style={"display": "flex", "alignItems": "center", "marginTop": "0.5rem"},
                                ),
                            ],
                            width=12,
                            lg=9,
                            className="mb-3",
                        ),
                    ],
                    className="align-items-start",
                ),

                # Drives auto-play; toggled on/off by the Play button callback.
                dcc.Interval(id="map-play-interval", interval=900, disabled=True),

                dbc.Row(
                    [
                        dbc.Col(
                            dcc.Loading(
                                html.Div(
                                    [
                                        dcc.Graph(
                                            id="renewable-choropleth",
                                            style={"height": "560px"},
                                        ),
                                        dcc.Tooltip(id="country-tooltip"),
                                    ],
                                    style={"height": "560px"},  # wrapper matches, so Loading overlay sizes correctly
                                ),
                                type="circle",
                                delay_show=500,
                                delay_hide=0,
                            ),
                            width=8,
                        ),
                        dbc.Col(
                            html.Div(
                                id="country-detail-panel",
                                children=html.Div(
                                    "Click a country on the map to see its energy mix.",
                                    className="text-muted",
                                    style={"padding": "2rem", "textAlign": "center"},
                                ),
                                style={
                                    "height": "560px",
                                    "border": "1px solid #e2e8e5",
                                    "borderRadius": "12px",
                                    "overflowY": "auto",
                                    "padding": "1rem",
                                    "backgroundColor": "#fbfcfb",
                                },
                            ),
                            width=4,
                        ),
                    ]
                ),
            ],
            fluid=True,
            style={"padding": "1rem 2rem"},
        )
    )