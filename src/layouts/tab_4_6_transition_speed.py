"""Layout for Section 4.6: Renewable Transition Speed Analysis.

Restructured dashboard with:
  1. KPI cards showing key transition metrics
  2. Enhanced heatmap with improved styling
  3. Transition Intelligence panel with insights
  4. Three coordinated charts: Top Leaders, Regional Treemap, Growth Quadrant
"""

from dash import dcc, html
import dash_bootstrap_components as dbc

from src import config

SOURCE_TYPE_OPTIONS = {
    "renewables_share_elec": "All renewables",
    "solar_share_elec": "Solar",
    "wind_share_elec": "Wind",
    "hydro_share_elec": "Hydro",
}

DEFAULT_MAJOR_ECONOMIES = [
    "United States", "China", "India", "Germany", "Japan",
    "Brazil", "Russia", "United Kingdom", "France", "Canada",
]

DECADE_OPTIONS = ["1990s", "2000s", "2010s", "2020s"]
SORT_OPTIONS = [
    {"label": "Highest Average Transition Speed", "value": "avg_speed"},
    {"label": "Alphabetical", "value": "alphabetical"},
    {"label": "Region", "value": "region"},
    {"label": "Current Renewable Share", "value": "current_share"},
]


def make_kpi_card(title: str, value: str, icon: str, color: str = "primary", card_id: str = None) -> dbc.Card:
    """Create a KPI card with icon and value."""
    return dbc.Card(
        dbc.CardBody(
            [
                html.Div(
                    [
                        html.Span(icon, className="me-2", style={"fontSize": "1.2rem"}),
                        html.Span(title, className="text-muted small fw-semibold"),
                    ],
                    className="mb-1"
                ),
                html.H4(value, className="fw-bold mb-0", style={"color": f"var(--bs-{color})"}, id=card_id),
            ]
        ),
        className="border-0 shadow-sm h-100",
        style={"borderRadius": "8px"}
    )


def make_tab_4_6(country_options: list[str], default_countries: list[str]) -> html.Div:
    return html.Div(
        [
            # Store for coordinated interactions
            dcc.Store(id="selected-country-store"),
            
            # Header Section
            dbc.Container(
                [
                    html.Div(
                        [
                            html.H2(
                                "Renewable Transition Speed Analysis",
                                className="fw-bold mb-1",
                                style={"color": "#2c3e50", "fontSize": "1.4rem"}
                            ),
                            html.P(
                                "Who transitioned the fastest, when did it happen, and who leads today?",
                                className="text-muted mb-0",
                                style={"fontSize": "0.85rem"}
                            ),
                        ],
                        className="py-2"
                    ),
                ],
                fluid=True,
                className="px-4"
            ),

            # Filter Bar
            dbc.Container(
                [
                    dbc.Card(
                        dbc.CardBody(
                            [
                                dbc.Row(
                                    [
                                        dbc.Col(
                                            [
                                                html.Label("Countries", className="fw-semibold small mb-1"),
                                                dcc.Dropdown(
                                                    id="heatmap-country-select",
                                                    options=[{"label": c, "value": c} for c in country_options],
                                                    value=default_countries,
                                                    multi=True,
                                                    placeholder="Select countries...",
                                                    style={"fontSize": "0.85rem"}
                                                ),
                                            ],
                                            width=6,
                                        ),
                                        dbc.Col(
                                            [
                                                html.Label("Decade", className="fw-semibold small mb-1"),
                                                dcc.Dropdown(
                                                    id="decade-filter",
                                                    options=[{"label": d, "value": d} for d in DECADE_OPTIONS],
                                                    value=DECADE_OPTIONS,
                                                    multi=True,
                                                    style={"fontSize": "0.85rem"}
                                                ),
                                            ],
                                            width=6,
                                        ),
                                    ],
                                    className="g-2"
                                ),
                            ]
                        ),
                        className="border-0 shadow-sm mb-2",
                        style={"borderRadius": "8px"}
                    ),
                ],
                fluid=True,
                className="px-4"
            ),

            # KPI Cards Row
            dbc.Container(
                [
                    dbc.Row(
                        [
                            dbc.Col(
                                make_kpi_card("Fastest Country", "Loading...", "", "success", "kpi-fastest-country"),
                                width=2,
                            ),
                            dbc.Col(
                                make_kpi_card("Best Decade", "Loading...", "", "info", "kpi-best-decade"),
                                width=2,
                            ),
                            dbc.Col(
                                make_kpi_card("Current Leader", "Loading...", "", "warning", "kpi-current-leader"),
                                width=2,
                            ),
                            dbc.Col(
                                make_kpi_card("Slowest Growth", "Loading...", "", "secondary", "kpi-slowest-growth"),
                                width=2,
                            ),
                            dbc.Col(
                                make_kpi_card("Largest Gain", "Loading...", "", "primary", "kpi-largest-gain"),
                                width=2,
                            ),
                            dbc.Col(
                                make_kpi_card("Biggest Jump", "Loading...", "", "success", "kpi-biggest-jump"),
                                width=2,
                            ),
                        ],
                        className="g-2 mb-2"
                    ),
                ],
                fluid=True,
                className="px-4"
            ),

            # Main Row: Heatmap (75%) + Top Leaders (25%)
            dbc.Container(
                [
                    dbc.Row(
                        [
                            # Heatmap Column (58%)
                            dbc.Col(
                                [
                                    dcc.Loading(
                                        dcc.Graph(
                                            id="transition-heatmap",
                                            style={"height": "600px"},
                                            config={
                                                "displayModeBar": "hover",
                                                "displaylogo": False,
                                            }
                                        ),
                                        type="circle"
                                    ),
                                ],
                                width=7,
                            ),
                            # Right Panel Column (42%) - Top Leaders
                            dbc.Col(
                                [
                                    # Top Transition Leaders
                                    dbc.Card(
                                        dbc.CardBody(
                                            [
                                                
                                                dcc.Loading(
                                                    dcc.Graph(
                                                        id="top-leaders-chart",
                                                        style={"height": "550px"},
                                                        config={
                                                            "displayModeBar": False,
                                                            "displaylogo": False,
                                                        }
                                                    ),
                                                    type="circle"
                                                ),
                                            ]
                                        ),
                                        className="border-0 shadow-sm h-100",
                                        style={"borderRadius": "8px"}
                                    ),
                                ],
                                width=5,
                            ),
                        ],
                        className="g-2"
                    ),
                ],
                fluid=True,
                className="px-4"
            ),
        ],
        style={
            "background": "#ffffff",
            "height": "100vh",
            "overflow": "auto"
        }
    )
