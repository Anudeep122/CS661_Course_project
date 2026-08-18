"""Layout for Section 4.2: Country-Level Energy Mix Evolution.

Stacked area chart of electricity-generation share by source, for a single
selected country, over an adjustable year range. The right-hand sidebar
replaces the old bottom legend with a checkbox list (which also drives
trace visibility), a brief auto-generated "quick take" on the current
selection, and a button that opens the full per-source breakdown in a modal.
"""

from dash import dcc, html
import dash_bootstrap_components as dbc

from src import config

DEFAULT_COUNTRY = "India"

# The full dataset goes back to 1900, but sub-source (solar/wind/biofuel)
# reporting is sparse-to-absent before the mid-1980s for almost every
# country. Starting the slider there keeps the default view meaningful
# instead of opening on a century of flat/empty data.
DISPLAY_MIN_YEAR = 1985

# Shared "card" look for the sidebar sections, so the checklist / quick-take
# / detail-button blocks read as one coherent panel rather than three
# separate floating pieces.
_CARD_STYLE = {
    "background": "#f8fafc",
    "border": "1px solid #e5e7eb",
    "borderRadius": "10px",
    "padding": "14px 16px",
    "marginBottom": "14px",
}
_CARD_HEADER_STYLE = {
    "fontWeight": "700",
    "fontSize": "16px",
    "color": "#111827",
    "marginBottom": "10px",
    "textTransform": "uppercase",
    "letterSpacing": "0.03em",
    "textAlign": "center",
}


def make_tab_4_2(country_options: list[str], min_year: int, max_year: int) -> html.Div:
    slider_min = max(min_year, DISPLAY_MIN_YEAR)

    return html.Div(
        dbc.Container(
            [
                html.H3("Country-Level Energy Mix Evolution", className="mt-0",style={"fontSize": "1.4rem"}),
                # html.H3("4.2 Country-Level Energy Mix Evolution", className="mt-4", style={"fontSize": "1.4rem"}),
                html.P(
                    "Select a country to see how its electricity generation mix has "
                    "shifted among various sources over time.",
                    className="text-muted",
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                html.Label("Country", style={"fontWeight": "600"}),
                                dcc.Dropdown(
                                    id="mix-country-dropdown",
                                    options=[{"label": c, "value": c} for c in country_options],
                                    value=DEFAULT_COUNTRY
                                    if DEFAULT_COUNTRY in country_options
                                    else country_options[0],
                                    clearable=False,
                                ),
                            ],
                            width=12,
                            lg=3,
                            className="mb-3 mb-lg-0",
                        ),
                        dbc.Col(
                            [
                                html.Label("Year range", style={"fontWeight": "600"}),
                                dcc.RangeSlider(
                                    id="mix-year-range",
                                    min=slider_min,
                                    max=max_year,
                                    step=1,
                                    value=[slider_min, max_year],
                                    marks={
                                        y: str(y)
                                        for y in range(slider_min, max_year + 1, 5)
                                    },
                                    tooltip={"placement": "bottom", "always_visible": False},
                                ),
                            ],
                            width=12,
                            lg=9,
                        ),
                    ],
                    className="mb-4 align-items-end",
                ),
                dbc.Row(
                    [
                        # Chart and sidebar now split the width evenly.
                        dbc.Col(
                            html.Div(
                                [
                                    dcc.Loading(
                                        dcc.Graph(
                                            id="energy-mix-area",
                                            style={"height": "560px"},
                                            config={"displayModeBar": True, "displaylogo": False},
                                            clear_on_unhover=True,
                                        ),
                                        type="circle",
                                    ),
                                    # Custom hover card: Plotly's native hover
                                    # box is plain SVG and can't have rounded
                                    # corners/shadow, so it's disabled on every
                                    # trace (hoverinfo="none" in the callback)
                                    # and this positioned div is built instead,
                                    # driven by the same hoverData.
                                    html.Div(
                                        id="mix-custom-tooltip",
                                        style={"display": "none"},
                                    ),
                                ],
                                className="viz-card",
                                style={"position": "relative"},
                            ),
                            width=12,
                            lg=8,
                            className="mb-3 mb-lg-0",
                        ),
                        dbc.Col(
                            [
                            
                                # Checkbox legend, laid out as a 2-column
                                # grid so 9 items don't eat a full column
                                # of vertical space.
                                html.Div(
                                    [
                                        html.Div("Sources", style=_CARD_HEADER_STYLE),
                                        dcc.Checklist(
                                            id="mix-source-checklist",
                                            options=[],
                                            value=[],
                                            style={
                                                "display": "grid",
                                                "gridTemplateColumns": "max-content max-content",
                                                "columnGap": "20px",
                                                "rowGap": "6px",
                                                "justifyContent": "center",
                                            },
                                            labelStyle={
                                                "display": "flex",
                                                "alignItems": "center",
                                                "marginBottom": "0",
                                            },
                                            inputStyle={"marginRight": "8px"},
                                        ),
                                    ],
                                    style=_CARD_STYLE,
                                ),
                                # Brief, always-visible auto-summary of the
                                # current country/year-range selection.
                                html.Div(
                                    [
                                        html.Div("Quick take", style=_CARD_HEADER_STYLE),
                                        html.Div(id="mix-quick-inference"),
                                    ],
                                    style=_CARD_STYLE,
                                ),
                                # Full per-source breakdown now opens in a
                                # centered modal instead of expanding inline.
                                html.Div(
                                    dbc.Button(
                                        "View Detailed Inference",
                                        id="mix-detail-toggle",
                                        n_clicks=0,
                                        color="success",
                                        className="w-100",
                                        style={
                                            "borderRadius": "8px",
                                            "fontWeight": "600",
                                            "fontSize": "14px",
                                            "padding": "10px 16px",
                                            "letterSpacing": "0.02em",
                                        },
                                    ),
                                    style=_CARD_STYLE,
                                ),
                                dbc.Offcanvas(
                                    html.Div(id="mix-detailed-inference"),
                                    id="mix-detail-modal",
                                    title="Detailed Breakdown",
                                    is_open=False,
                                    placement="end",
                                    # Offcanvas defaults to full viewport
                                    # height regardless of content, which is
                                    # what left the big empty gap below the
                                    # bullets. top/height/maxHeight below turn
                                    # it into a content-sized floating panel.
                                    # IMPORTANT: no inline "transform" here --
                                    # Bootstrap's slide-in animation works by
                                    # transitioning the offcanvas's own
                                    # transform (translateX) when it opens,
                                    # and an inline transform override sits on
                                    # top of the class permanently, freezing
                                    # that transition (that's why the last
                                    # version had no slide-in animation).
                                    style={
                                        "width": "420px",
                                        "maxWidth": "90vw",
                                        "top": "12%",
                                        "right": "24px",  # a gap from the
                                        # right edge instead of flush against it
                                        "bottom": "auto",
                                        "height": "auto",
                                        "maxHeight": "80vh",
                                        "overflowY": "auto",
                                        "borderRadius": "16px",
                                        "boxShadow": "-4px 4px 24px rgba(15,23,42,0.18)",
                                    },
                                ),
                            ],
                            width=12,
                            lg=4,
                        ),
                    ]
                ),
            ],
            fluid=True,
            style={"padding": "1rem 2rem"},
        )
    )