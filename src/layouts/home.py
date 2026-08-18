"""Home screen: a bento-style grid of clickable preview cards, one per
section (4.1-4.7).

4.1 gets a live, rotatable mini-globe with its own year slider (1985-2025)
and a play/pause control. Dragging rotates/zooms the globe directly; a
double-click opens the full 4.1 tab. The current year is drawn as a large,
low-opacity watermark inside the globe's own dark background (matching the
gapminder charts' year watermark) instead of a separate HTML label.
Every other card is an icon + title + description tile that reveals a
screenshot preview on hover.
"""

import pandas as pd
import plotly.graph_objects as go
from dash import dcc, html

from src import config

_ICON_CARDS = [
    ("tab-4-2", "mix", "\u26A1", "Energy Mix Evolution",
     "Track how a country's electricity sources have shifted over time."),
    ("tab-4-3", "gdp1", "\U0001F4B9", "GDP vs Energy Use",
     "See how economic growth tracks with energy consumption."),
    ("tab-4-4", "gdp2", "\U0001F3ED", "GDP vs Emissions",
     "Compare prosperity against carbon output, country by country."),
    ("tab-4-5", "comp", "\u2696\uFE0F", "Cross Country Trends",
     "Put two or more countries side by side across key metrics."),
    ("tab-4-6", "speed", "\U0001F680", "Transition Speed",
     "Who's decarbonizing fastest, and who's lagging behind."),
    ("tab-4-7", "event", "\U0001F4C5", "Event Impact Analysis",
     "See how policy shocks and global events moved the numbers."),
]

_STATIC_THUMBS = {
    "tab-4-2": "/assets/thumb_4_2.png",
    "tab-4-3": "/assets/thumb_4_3.png",
    "tab-4-4": "/assets/thumb_4_4.png",
    "tab-4-5": "/assets/thumb_4_5.png",
    "tab-4-6": "/assets/thumb_4_6.png",
    "tab-4-7": "/assets/thumb_4_7.png",
}

# Preview slider is intentionally narrower than the full 4.1 map's range --
# just enough to show the trend without cluttering a small card.
PREVIEW_MIN_YEAR = 1985
PREVIEW_MAX_YEAR = 2025


def build_mini_globe(df: pd.DataFrame, year: int) -> go.Figure:
    """Lightweight orthographic globe for a given year, with the year
    drawn as a large low-opacity watermark in a corner. Reused by
    callbacks_home.py to redraw on slider/play changes."""
    year_df = df[df["year"] == year].dropna(subset=[config.RENEWABLE_METRIC])

    fig = go.Figure(
        go.Choropleth(
            locations=year_df["iso_code"],
            z=year_df[config.RENEWABLE_METRIC],
            colorscale=config.RENEWABLE_COLOR_SCALE,
            zmin=0,
            zmax=100,
            showscale=False,
            marker_line_color="#2a2a2a",
            marker_line_width=0.3,
            hoverinfo="skip",
        )
    )
    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        uirevision="home-globe",  # preserves rotation/zoom across year changes
        geo=dict(
            projection_type="orthographic",
            showframe=False,
            showcoastlines=False,
            showland=True,
            landcolor="#e8e8e8",
            showocean=True,
            oceancolor="#123242",
            bgcolor="rgba(0,0,0,0)",
        ),
        annotations=[
            dict(
                text=str(year),
                xref="paper",
                yref="paper",
                x=0.96,
                y=0.06,
                xanchor="right",
                yanchor="bottom",
                showarrow=False,
                font=dict(size=52, color="rgba(255,255,255,0.16)", family="Arial, sans-serif"),
            )
        ],
    )
    return fig


def _globe_card(df: pd.DataFrame, years: list[int]) -> html.Div:
    preview_years = [y for y in years if PREVIEW_MIN_YEAR <= y <= PREVIEW_MAX_YEAR]
    if not preview_years:
        preview_years = years
    slider_min = min(preview_years)
    slider_max = max(preview_years)

    play_icon = html.Div(className="icon-triangle", id="home-globe-play-icon")

    return html.Div(
        [
            dcc.Graph(
                id="home-globe-graph",
                figure=build_mini_globe(df, slider_max),
                config={"displayModeBar": False, "scrollZoom": True},
                className="home-card-media--graph",
            ),
            dcc.Interval(id="home-globe-play-interval", interval=700, disabled=True),
            html.Div(
                [
                    html.Button(
                        play_icon,
                        id="home-globe-play-button",
                        n_clicks=0,
                        className="home-globe-play-btn",
                    ),
                    dcc.Slider(
                        id="home-globe-year-slider",
                        min=slider_min,
                        max=slider_max,
                        step=1,
                        value=slider_max,
                        marks={},
                        className="home-globe-slider",
                    ),
                ],
                className="home-globe-controls",
            ),
            html.Div("Global Renewable Energy Adoption Map", className="home-card-label",style={"fontSize": "1.4rem", "textAlign": "center"}),
            html.Button(
                id="globe-dblclick-trigger",
                n_clicks=0,
                style={"display": "none","textAlign": "center"},
            ),
        ],
        id="home-card-4-1",
        className="home-card home-card--globe",
    )

def _icon_card(tab_id: str, area_key: str, icon: str, title: str, desc: str) -> html.Div:
    thumb = _STATIC_THUMBS.get(tab_id)
    return html.Div(
        [
            html.Div(
                className="home-icon-hover-media",
                style={"backgroundImage": f"url('{thumb}')"} if thumb else {},
            ),
            html.Div(icon, className="icon-watermark"),
            html.Div(title, className="title"),
            html.Div(desc, className="desc"),
        ],
        id=f"home-card-{tab_id.split('-', 1)[1]}",
        n_clicks=0,
        className=f"home-icon-card home-card--{area_key} home-icon-card--{area_key}",
    )


def make_home(df: pd.DataFrame, years: list[int]) -> html.Div:
    cards = [_globe_card(df, years)] + [
        _icon_card(tab_id, key, icon, title, desc)
        for tab_id, key, icon, title, desc in _ICON_CARDS
    ]

    return html.Div(
        [
            html.Div(
                [
                    html.H3("World Energy Transition Dashboard"),
                    html.P(
                        "Explore global energy transition data through seven interactive views. "
                        "Click any section below to dive in.",
                        className="text-muted",
                    ),
                ],
                className="home-intro",
            ),
            html.Div(cards, className="home-grid"),
        ]
    )