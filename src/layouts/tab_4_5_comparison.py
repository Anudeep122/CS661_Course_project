"""Layout for Section 4.5: Cross-Country Renewable Energy Comparison.

Clean executive-style dashboard for cross-country renewable energy comparison.
"""

from dash import dcc, html
import dash_bootstrap_components as dbc

DEFAULT_COUNTRIES = ["India", "China", "United States", "Germany", "Brazil"]
MAX_COUNTRIES = 5

# Policy events for annotations
EVENTS = {
    "kyoto_1997": {
        "year": 1997,
        "label": "Kyoto Protocol",
        "description": "International treaty committing countries to reduce greenhouse gas emissions"
    },
    "gfc_2008": {
        "year": 2008,
        "label": "Global Financial Crisis",
        "description": "Economic downturn that impacted energy investments globally"
    },
    "paris_2015": {
        "year": 2015,
        "label": "Paris Agreement",
        "description": "Landmark climate accord to limit global warming to 2°C"
    },
    "covid_2020": {
        "year": 2020,
        "label": "COVID-19 Pandemic",
        "description": "Global pandemic causing energy demand shock and supply disruptions"
    },
}


def make_tab_4_5(country_options: list[str]) -> html.Div:
    """Create clean executive-style cross-country comparison dashboard."""
    defaults = [c for c in DEFAULT_COUNTRIES if c in country_options][:MAX_COUNTRIES]

    return html.Div(
        [
            # Clean Header Section
            dbc.Container(
                [
                    html.Div(
                        [
                            html.H2(
                                "Cross-Country Renewable Energy Comparison",
                                className="fw-bold mb-1",
                                style={
                                    "color": "#2c3e50",
                                    "fontSize": "1.4rem"
                                }
                            ),
                            html.P(
                                "Compare renewable electricity trends across countries and discover long-term leaders, "
                                "emerging performers, and countries with slower renewable transitions.",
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
            
            # Simple Control Bar
            dbc.Container(
                [
                    dbc.Card(
                        dbc.CardBody(
                            [
                                dbc.Row(
                                    [
                                        # Country Multi-Select (Left)
                                        dbc.Col(
                                            [
                                                html.Label(
                                                    "Countries (max 5)",
                                                    className="fw-semibold small mb-1"
                                                ),
                                                dcc.Dropdown(
                                                    id="compare-country-dropdown",
                                                    options=[{"label": c, "value": c} for c in country_options],
                                                    value=defaults,
                                                    multi=True,
                                                    placeholder="Select countries...",
                                                    style={"fontSize": "0.85rem"}
                                                ),
                                                html.Div(
                                                    id="compare-country-warning",
                                                    style={"color": "#dc3545", "fontSize": "0.75rem", "marginTop": "0.2rem"}
                                                ),
                                            ],
                                            width=4,
                                        ),
                                        # Year Range Slider (Right)
                                        dbc.Col(
                                            [
                                                html.Label(
                                                    "Year Range",
                                                    className="fw-semibold small mb-1"
                                                ),
                                                dcc.RangeSlider(
                                                    id="compare-year-slider",
                                                    min=1985,
                                                    max=2025,
                                                    step=1,
                                                    value=[1990, 2023],
                                                    marks={
                                                        1985: "1985",
                                                        1995: "1995",
                                                        2005: "2005",
                                                        2015: "2015",
                                                        2025: "2025"
                                                    },
                                                    tooltip={"placement": "bottom", "always_visible": False}
                                                ),
                                            ],
                                            width=5,
                                        ),
                                        # Metric Toggle (Right)
                                        dbc.Col(
                                            [
                                                html.Label(
                                                    "Metric",
                                                    className="fw-semibold small mb-1"
                                                ),
                                                dcc.RadioItems(
                                                    id="compare-metric-toggle",
                                                    options=[
                                                        {"label": " Renewable Share (%)", "value": "share"},
                                                        {"label": " Raw Value (TWh)", "value": "raw"},
                                                    ],
                                                    value="share",
                                                    labelStyle={"display": "block", "marginBottom": "0.3rem", "fontSize": "0.8rem"},
                                                    inputStyle={"marginRight": "0.4rem"}
                                                ),
                                            ],
                                            width=3,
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
            
            # Main Dashboard Row - Two Columns
            dbc.Container(
                [
                    dbc.Row(
                        [
                            # Left Column (75%) - Line Chart
                            dbc.Col(
                                [
                                    dcc.Loading(
                                        dcc.Graph(
                                            id="compare-line-chart",
                                            style={"height": "100%"},
                                            config={
                                                "displayModeBar": "hover",
                                                "displaylogo": False,
                                                "modeBarButtonsToRemove": ["lasso2d", "select2d"]
                                            }
                                        ),
                                        type="circle",
                                        style={"height": "100%"}
                                    ),
                                ],
                                width=8,
                                style={"height": "100%"}
                            ),
                            # Right Column (25%) - Performance Summary
                            dbc.Col(
                                [
                                    dbc.Card(
                                        dbc.CardBody(
                                            [
                                                html.H6(
                                                    "Performance Summary",
                                                    className="fw-bold mb-2",
                                                    style={"fontSize": "0.9rem"}
                                                ),
                                                html.Div(id="performance-summary-content", style={"fontSize": "0.8rem"}),
                                            ]
                                        ),
                                        className="border-0 shadow-sm h-100",
                                        style={
                                            "borderRadius": "8px",
                                            "height": "100%",
                                            "overflow": "hidden"
                                        }
                                    ),
                                ],
                                width=4,
                                style={"height": "100%"}
                            ),
                        ],
                        className="g-2",
                        style={"height": "100%"}
                    ),
                ],
                fluid=True,
                className="px-4 flex-grow-1",
                style={"minHeight": 0, "paddingBottom": "15px"}
            ),
        ],
        style={
            "background": "#ffffff",
            "height": "100vh",
            "overflow": "hidden",
            "display": "flex",
            "flexDirection": "column"
        }
    )
