"""Layout for Section 4.7: Country Transition Explorer."""

from dash import dcc, html
import dash_bootstrap_components as dbc

# All available events
EVENTS = {
    "chernobyl_1986": {"year": 1986, "label": "Chernobyl Disaster (1986)"},
    "kyoto_1997": {"year": 1997, "label": "Kyoto Protocol (1997)"},
    "gfc_2008": {"year": 2008, "label": "Global Financial Crisis (2008)"},
    "fukushima_2011": {"year": 2011, "label": "Fukushima Disaster (2011)"},
    "paris_2015": {"year": 2015, "label": "Paris Agreement (2015)"},
    "covid_2020": {"year": 2020, "label": "COVID-19 Pandemic (2020)"},
    "ukraine_2022": {"year": 2022, "label": "Russia-Ukraine Crisis (2022)"},
}

def make_tab_4_7(country_options: list[str]) -> html.Div:
    """Create single-screen layout for Country Transition Explorer."""
    return html.Div(
        [
            # Title Container (5%)
            dbc.Container(
                [
                    html.Div(
                        [
                            html.H2(
                                "Global Event Impact on the Grid",
                                className="fw-bold mb-0",
                                style={"color": "#2c3e50", "fontSize": "1.4rem"}
                            ),
                            html.P(
                                "How a global event has impacted the enrgy grid and did the grid become cleaner.",
                                className="text-muted mb-0",
                                style={"fontSize": "0.85rem"}
                            ),
                        ],
                    ),
                ],
                fluid=True,
                className="px-4 d-flex flex-column justify-content-center",
                style={"flex": "0 0 5%"}
            ),

            # Clean Header & Control Bar (8%)
            dbc.Container(
                [
                    dbc.Card(
                        dbc.CardBody(
                            [
                                dbc.Row(
                                    [
                                        # Country Select
                                        dbc.Col(
                                            [
                                                html.Label("Country", className="fw-semibold small mb-1"),
                                                dcc.Dropdown(
                                                    id="event-country-select",
                                                    options=[{"label": c, "value": c} for c in country_options],
                                                    value="Germany",
                                                    multi=False,
                                                    clearable=False,
                                                    style={"fontSize": "0.85rem"}
                                                ),
                                            ],
                                            width=3,
                                        ),
                                        # Event Select
                                        dbc.Col(
                                            [
                                                html.Label("Event", className="fw-semibold small mb-1"),
                                                dcc.Dropdown(
                                                    id="event-select",
                                                    options=[{"label": v["label"], "value": k} for k, v in EVENTS.items()],
                                                    value="paris_2015",
                                                    clearable=False,
                                                    style={"fontSize": "0.85rem"}
                                                ),
                                            ],
                                            width=3,
                                        ),
                                        # Metric Select
                                        dbc.Col(
                                            [
                                                html.Label("Metric", className="fw-semibold small mb-1"),
                                                dcc.RadioItems(
                                                    id="event-metric-toggle",
                                                    options=[
                                                        {"label": " Raw TWh ", "value": "twh"},
                                                        {"label": " % Contribution ", "value": "percent"},
                                                    ],
                                                    value="twh",
                                                    inline=True,
                                                    labelStyle={"display": "inline-block", "marginRight": "10px", "fontSize": "0.85rem"},
                                                    inputStyle={"marginRight": "5px"}
                                                ),
                                            ],
                                            width=3,
                                            className="d-flex flex-column justify-content-center"
                                        ),
                                        # Window Select
                                        dbc.Col(
                                            [
                                                html.Label("Comparison Window", className="fw-semibold small mb-1"),
                                                dcc.RadioItems(
                                                    id="event-window-select",
                                                    options=[
                                                        {"label": " ±3 Years ", "value": 3},
                                                        {"label": " ±5 Years ", "value": 5},
                                                        {"label": " ±10 Years ", "value": 10},
                                                    ],
                                                    value=3,
                                                    inline=True,
                                                    labelStyle={"display": "inline-block", "marginRight": "15px", "fontSize": "0.85rem"},
                                                    inputStyle={"marginRight": "5px"}
                                                ),
                                            ],
                                            width=3,
                                            className="d-flex flex-column justify-content-center"
                                        ),
                                    ],
                                    className="g-2 align-items-center"
                                ),
                            ],
                            className="p-2"
                        ),
                        className="border-0 shadow-sm m-0 h-100",
                        style={"borderRadius": "8px", "display": "flex", "flexDirection": "column", "justifyContent": "center"}
                    ),
                ],
                fluid=True,
                className="px-4 py-0",
                style={"flex": "0 0 8%"}
            ),
            
            # Main Dynamic Content Row (Charts & Insights)
            dbc.Container(
                [
                    dcc.Loading(
                        dbc.Row([
                            dbc.Col(
                                html.Div([
                                    dcc.Graph(id="event-bar-chart", style={"height": "100%"}, clear_on_unhover=True)
                                ], style={"position": "relative", "height": "100%"}), 
                                id="event-bar-chart-col", width=5
                            ),
                            dbc.Col(
                                dcc.Graph(id="event-carbon-line", style={"height": "100%"}), 
                                id="event-carbon-line-col", width=4
                            ),
                            dbc.Col(
                                html.Div(id="event-insights-container", style={"height": "100%", "display": "flex", "flexDirection": "column"}),
                                id="event-insights-col", width=3
                            )
                        ], className="g-3 m-0", id="event-main-row", style={"height": "100%"}),
                        type="circle",
                        style={"height": "100%", "display": "flex", "flexDirection": "column"}
                    )
                ],
                fluid=True,
                className="px-4 py-0",
                style={"flex": "0 0 87%", "display": "flex", "flexDirection": "column", "overflow": "hidden"}
            ),
        ],
        style={
            "background": "#ffffff",
            "height": "calc(100vh - 130px)",
            "overflow": "hidden",
            "display": "flex",
            "flexDirection": "column"
        }
    )
