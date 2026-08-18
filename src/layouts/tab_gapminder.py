"""
Reusable layout for a Gapminder-style animated scatter plot.

Used by both 4.3 (GDP vs energy consumption) and 4.4 (GDP vs emissions) --
they're structurally identical, just with a different y-axis metric, so this
one component is parameterized and instantiated twice in app.py with a
different `id_prefix` for each tab.
"""

from dash import dcc, html
import dash_bootstrap_components as dbc

from src import config


def make_tab_gapminder(
    id_prefix: str,
    section_number: str,
    title: str,
    subtitle: str,
    min_year: int,
    max_year: int,
) -> html.Div:
    return html.Div(
        dbc.Container(
            [
                html.H3(f"{title}", className="mt-0",style={"fontSize": "1.4rem"}),
                html.P(subtitle, className="text-muted"),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                html.Label("Region filter", style={"fontWeight": "600"}),
                                dcc.Dropdown(
                                    id=f"{id_prefix}-region-filter",
                                    options=[{"label": r, "value": r} for r in config.CONTINENT_ORDER],
                                    value=config.CONTINENT_ORDER,
                                    multi=True,
                                ),
                            ],
                            width=6,
                        ),
                        dbc.Col(
                            [
                                html.Label("Highlight country (optional)", style={"fontWeight": "600"}),
                                dcc.Dropdown(
                                    id=f"{id_prefix}-highlight-country",
                                    options=[],
                                    value=None,
                                    clearable=True,
                                    placeholder="Type a country name...",
                                ),
                            ],
                            width=6,
                        ),
                    ],
                    className="mb-2",
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                html.Label("Animation speed", style={"fontWeight": "600"}),
                                dcc.RadioItems(
                                    id=f"{id_prefix}-speed",
                                    options=[
                                        {"label": " Slow", "value": "slow"},
                                        {"label": " Normal", "value": "normal"},
                                        {"label": " Fast", "value": "fast"},
                                    ],
                                    
                                    value="normal",
                                    inline=True,
                                    labelStyle={"marginRight": "1rem"},
                                    inputStyle={"marginRight": "0.3rem"},
                                ),
                            ],
                            width=6,
                        ),
                        dbc.Col(
                            [
                                html.Label("Axis scale", style={"fontWeight": "600"}),
                                dcc.RadioItems(
                                    id=f"{id_prefix}-scale",
                                    options=[
                                        {"label": " Log (recommended)", "value": "log"},
                                        {"label": " Linear", "value": "linear"},
                                    ],
                                    value="log",
                                    inline=True,
                                    labelStyle={"marginRight": "1rem"},
                                    inputStyle={"marginRight": "0.3rem"},
                                ),
                            ],
                            width=6,
                        ),
                    ],
                    className="mb-100",
                ),
                html.Div(
                    [
                        dcc.Loading(
                            dcc.Graph(
                                id=f"{id_prefix}-scatter",
                                style={"height": "600px"},
                                clear_on_unhover=True,
                            ),
                            type="circle",
                        ),
                        # Custom hover tooltip: Plotly's native hover box is
                        # plain SVG text and can't embed an image, so this
                        # card is built and positioned by a callback
                        # (Input: hoverData) instead, letting it show a real
                        # flag PNG plus nicer styling than the native box.
                        html.Div(
                            id=f"{id_prefix}-custom-tooltip",
                            style={"display": "none"},
                        ),
                    ],
                    style={"position": "relative"},
                ),
            ],
            fluid=True,
            style={"padding": "1rem 2rem"},
        )
    )
