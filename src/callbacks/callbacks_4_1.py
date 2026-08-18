"""Callbacks for Section 4.1: Global Renewable Energy Adoption Map."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, State, html
import dash_bootstrap_components as dbc

from src import config

# Sources shown in the country-detail donut / breakdown, in a fixed order.
# First four are non-renewable, last four are renewable — this split is used
# to build the two-column breakdown below the renewable-vs-non-renewable bar.
MIX_SOURCES = ["coal", "oil", "gas", "nuclear", "hydro", "solar", "wind", "biofuel"]
NON_RENEWABLE_SOURCES = ["coal", "oil", "gas", "nuclear"]
RENEWABLE_SOURCES = ["hydro", "solar", "wind", "biofuel"]

# Colors for the "space" backdrop behind the orthographic globe.
SPACE_BG = "#0b1026"
OCEAN_COLOR = "#123242"
LAND_COLOR_DEFAULT = "#e8e8e8"

# Bar colors for the renewable-vs-non-renewable split.
NON_RENEWABLE_BAR_COLOR = "#6b7280"
RENEWABLE_BAR_COLOR = "#0b8a4f"


def register_callbacks(app, df: pd.DataFrame):

    # --- Choropleth map: driven by year slider + projection toggle ---
    @app.callback(
        Output("renewable-choropleth", "figure"),
        Input("map-year-slider", "value"),
        Input("map-projection-toggle", "value"),
    )
    def update_choropleth(year, projection_type):
        year_df = df[df["year"] == year].dropna(subset=[config.RENEWABLE_METRIC])

        fig = px.choropleth(
            year_df,
            locations="iso_code",
            color=config.RENEWABLE_METRIC,
            hover_name="country",
            custom_data=[
                config.RENEWABLE_METRIC,
                "fossil_share_elec",
                "primary_energy_consumption",
            ],
            color_continuous_scale=config.RENEWABLE_COLOR_SCALE,
            range_color=(0, 100),
            labels={config.RENEWABLE_METRIC: "Renewable share of electricity (%)"},
        )

        # --- Custom tooltip content & styling ---
        fig.update_traces(
            hovertemplate=(
                "<b>%{hovertext}</b><br>"
                "Renewable share: <b>%{customdata[0]:.1f}%</b><br>"
                "Fossil share: %{customdata[1]:.1f}%<br>"
                "Primary energy use: %{customdata[2]:,.0f} TWh"
                "<extra></extra>"
            ),
            marker_line_color="#2a2a2a",
            marker_line_width=0.4,
        )

        is_globe = projection_type == "orthographic"

        fig.update_layout(
            margin=dict(l=0, r=0, t=10, b=0),
            paper_bgcolor=SPACE_BG if is_globe else "#ffffff",
            # Locked per-projection so pan/zoom survives year changes, but
            # resets cleanly if the user switches globe <-> flat.
            uirevision=projection_type,
            geo=dict(
                projection_type=projection_type,
                showframe=False,
                showcoastlines=True,
                coastlinecolor="#3a3a3a",
                showland=True,
                landcolor=LAND_COLOR_DEFAULT,
                showocean=True,
                oceancolor=OCEAN_COLOR if is_globe else "#eef4f8",
                showlakes=False,
                bgcolor=SPACE_BG if is_globe else "#ffffff",
                fitbounds=False,
            ),
            coloraxis_colorbar=dict(
                title="% Renewable<br>(electricity)",
                tickfont=dict(color="#e8e8e8" if is_globe else "#2a2a2a"),
                title_font=dict(color="#e8e8e8" if is_globe else "#2a2a2a"),
            ),
            hoverlabel=dict(
                bgcolor="#fdfdfd",
                bordercolor="#0b3d2e",
                font=dict(family="Segoe UI, Arial, sans-serif", size=13, color="#1a1a1a"),
                align="left",
            ),
            # Smoothly animates color/shape changes between redraws instead
            # of a hard cut — this is what removes the "flicker" when the
            # year changes, especially during auto-play.
            transition=dict(duration=400, easing="cubic-in-out"),
        )
        return fig

    # --- Play button: toggles the auto-advance interval on/off ---
    @app.callback(
        Output("map-play-interval", "disabled"),
        Output("map-play-button", "children"),
        Output("map-play-button", "color"),
        Input("map-play-button", "n_clicks"),
        State("map-play-interval", "disabled"),
        prevent_initial_call=True,
    )
    def toggle_play(n_clicks, is_disabled):
        if is_disabled:
            # Currently paused -> start playing.
            return False, "\u23F8 Pause", "danger"
        # Currently playing -> pause.
        return True, "\u25B6 Play", "success"

    # --- Interval tick: advances the year slider by one year, looping ---
    @app.callback(
        Output("map-year-slider", "value"),
        Input("map-play-interval", "n_intervals"),
        State("map-year-slider", "value"),
        State("map-year-slider", "min"),
        State("map-year-slider", "max"),
        prevent_initial_call=True,
    )
    def advance_year(n_intervals, current_year, min_year, max_year):
        next_year = current_year + 1
        if next_year > max_year:
            next_year = min_year
        return next_year

    # --- Country side panel: driven by click + (always) current year ---
    @app.callback(
        Output("country-detail-panel", "children"),
        Input("renewable-choropleth", "clickData"),
        Input("map-year-slider", "value"),
    )
    def update_country_panel(click_data, year):
        if click_data is None:
            return html.Div(
                "Click a country on the map to see its energy mix.",
                className="text-muted",
                style={"padding": "2rem", "textAlign": "center"},
            )

        iso = click_data["points"][0]["location"]
        row = df[(df["iso_code"] == iso) & (df["year"] == year)]
        if row.empty:
            return html.Div(f"No data for {iso} in {year}.", className="text-muted")

        row = row.iloc[0]
        country_name = row["country"]

        stat_cards = dbc.Row(
            [
                dbc.Col(_stat_card("Renewable (elec.)", row.get(config.RENEWABLE_METRIC), "%"), width=6),
                dbc.Col(_stat_card("Fossil (elec.)", row.get("fossil_share_elec"), "%"), width=6),
                dbc.Col(_stat_card("GDP per capita", row.get("gdp_per_capita"), "$", is_currency=True), width=6),
                dbc.Col(_stat_card("Carbon / capita", row.get("carbon_per_capita"), "t"), width=6),
            ],
            className="mb-3",
        )

        mix_values = {s: row.get(f"{s}_share_elec") for s in MIX_SOURCES}
        mix_values = {k: v for k, v in mix_values.items() if pd.notna(v) and v > 0}

        if mix_values:
            donut_component = _make_donut(mix_values)
        else:
            donut_component = html.P("No energy-mix data available.", className="text-muted")

        renewable_pct = row.get(config.RENEWABLE_METRIC)
        bar_component = _make_renewable_bar(renewable_pct)

        if mix_values:
            columns_component = _make_source_columns(mix_values)
        else:
            columns_component = html.P("No source breakdown available.", className="text-muted")

        return html.Div(
            [
                html.H5(f"{country_name} ({year})", style={"fontWeight": "700"}),
                stat_cards,
                html.H6("Electricity mix", className="mt-2", style={"fontWeight": "600"}),
                donut_component,
                bar_component,
                dbc.Row(
                    [
                        dbc.Col(
                            html.Div(
                                "NON-RENEWABLE",
                                style={"fontSize": "0.7rem", "fontWeight": "700", "color": NON_RENEWABLE_BAR_COLOR},
                            ),
                            width=6,
                        ),
                        dbc.Col(
                            html.Div(
                                "RENEWABLE",
                                style={"fontSize": "0.7rem", "fontWeight": "700", "color": RENEWABLE_BAR_COLOR},
                            ),
                            width=6,
                        ),
                    ],
                    className="mb-1",
                ),
                columns_component,
            ]
        )


def _make_donut(mix_values: dict) -> html.Div:
    """Top-3 sources shown in the donut; everything else grouped as 'others'
    to avoid clutter. (The full breakdown is shown separately below, in the
    renewable / non-renewable columns.)"""
    sorted_items = sorted(mix_values.items(), key=lambda kv: kv[1], reverse=True)
    top_items = sorted_items[:3]
    other_items = sorted_items[3:]
    other_total = sum(v for _, v in other_items)

    labels = [k for k, _ in top_items]
    values = [v for _, v in top_items]
    colors = [config.ENERGY_SOURCE_COLORS.get(k, "#999") for k in labels]

    if other_total > 0:
        labels.append("others")
        values.append(other_total)
        colors.append("#a8a8a8")

    donut = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.55,
                textinfo="percent",
                textposition="outside",
                textfont=dict(size=12, color="#333"),
                marker=dict(colors=colors, line=dict(color="#ffffff", width=2)),
                hovertemplate="<b>%{label}</b><br>%{percent}<extra></extra>",
            )
        ]
    )
    donut.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        showlegend=False,
        height=220,
        hoverlabel=dict(
            bgcolor="#fdfdfd",
            bordercolor="#0b3d2e",
            font=dict(family="Segoe UI, Arial, sans-serif", size=13, color="#1a1a1a"),
        ),
    )

    return dcc_graph(donut)


def _make_renewable_bar(renewable_pct) -> html.Div:
    """A single split bar (left = non-renewable, right = renewable),
    styled like a match-prediction win-probability bar."""
    renewable_pct = 0.0 if pd.isna(renewable_pct) else max(0.0, min(100.0, float(renewable_pct)))
    non_renewable_pct = 100.0 - renewable_pct

    return html.Div(
        [
            html.Div(
                [
                    html.Span(f"{non_renewable_pct:.0f}%", style={"fontSize": "0.8rem", "fontWeight": "700", "color": NON_RENEWABLE_BAR_COLOR}),
                    html.Span(f"{renewable_pct:.0f}%", style={"fontSize": "0.8rem", "fontWeight": "700", "color": RENEWABLE_BAR_COLOR}),
                ],
                style={"display": "flex", "justifyContent": "space-between", "marginBottom": "4px"},
            ),
            html.Div(
                [
                    html.Div(style={"width": f"{non_renewable_pct}%", "backgroundColor": NON_RENEWABLE_BAR_COLOR, "height": "100%", "transition": "width 0.4s ease"}),
                    html.Div(style={"width": f"{renewable_pct}%", "backgroundColor": RENEWABLE_BAR_COLOR, "height": "100%", "transition": "width 0.4s ease"}),
                ],
                style={"display": "flex", "height": "14px", "borderRadius": "7px", "overflow": "hidden", "border": "1px solid #d8e0dc"},
            ),
        ],
        style={"marginTop": "0.75rem", "marginBottom": "0.75rem"},
    )


def _make_source_columns(mix_values: dict) -> html.Div:
    """Two columns of every source present in this country/year: non-renewable
    on the left, renewable on the right — aligned with the bar above."""
    non_renewable_items = sorted(
        [(k, v) for k, v in mix_values.items() if k in NON_RENEWABLE_SOURCES],
        key=lambda kv: kv[1],
        reverse=True,
    )
    renewable_items = sorted(
        [(k, v) for k, v in mix_values.items() if k in RENEWABLE_SOURCES],
        key=lambda kv: kv[1],
        reverse=True,
    )

    def _column(items):
        if not items:
            return [html.Div("\u2014", className="text-muted", style={"fontSize": "0.8rem", "padding": "2px 4px"})]
        rows = []
        for label, value in items:
            color = config.ENERGY_SOURCE_COLORS.get(label, "#999")
            rows.append(
                html.Div(
                    [
                        html.Span(
                            style={
                                "display": "inline-block",
                                "width": "8px",
                                "height": "8px",
                                "borderRadius": "50%",
                                "backgroundColor": color,
                                "marginRight": "6px",
                                "flexShrink": "0",
                            }
                        ),
                        html.Span(label.capitalize(), style={"flex": "1", "color": "#333", "fontSize": "0.8rem"}),
                        html.Span(f"{value:.1f}%", style={"fontSize": "0.8rem", "fontWeight": "600", "color": "#333"}),
                    ],
                    style={"display": "flex", "alignItems": "center", "padding": "2px 4px"},
                )
            )
        return rows

    return dbc.Row(
        [
            dbc.Col(_column(non_renewable_items), width=6),
            dbc.Col(_column(renewable_items), width=6),
        ],
        style={
            "backgroundColor": "#f4f8f6",
            "border": "1px solid #e2e8e5",
            "borderRadius": "10px",
            "padding": "0.4rem",
            "margin": "0",
        },
    )


def _stat_card(label: str, value, unit: str, is_currency: bool = False):
    if pd.isna(value):
        display = "N/A"
    elif is_currency:
        display = f"${value:,.0f}"
    else:
        display = f"{value:,.1f}{unit}"

    return html.Div(
        [
            html.Div(label, style={"fontSize": "0.75rem", "color": "#7a8a84"}),
            html.Div(display, style={"fontSize": "1.15rem", "fontWeight": "700", "color": "#0b3d2e"}),
        ],
        style={
            "backgroundColor": "#f4f8f6",
            "border": "1px solid #e2e8e5",
            "borderRadius": "10px",
            "padding": "0.6rem 0.9rem",
            "marginBottom": "0.6rem",
        },
    )


def dcc_graph(fig):
    # Local import to avoid a circular import with dash.dcc at module load time.
    from dash import dcc

    return dcc.Graph(figure=fig, config={"displayModeBar": False})