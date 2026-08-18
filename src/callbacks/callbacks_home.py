"""Callbacks for the home-screen mini globe: year slider, play/pause."""

import pandas as pd
from dash import Input, Output, State

from src.layouts.home import build_mini_globe


def register_callbacks(app, df: pd.DataFrame):
    @app.callback(
        Output("home-globe-graph", "figure"),
        Input("home-globe-year-slider", "value"),
    )
    def update_home_globe(year):
        return build_mini_globe(df, year)

    @app.callback(
        Output("home-globe-play-interval", "disabled"),
        Output("home-globe-play-icon", "className"),
        Input("home-globe-play-button", "n_clicks"),
        State("home-globe-play-interval", "disabled"),
        prevent_initial_call=True,
    )
    def toggle_globe_play(n_clicks, is_disabled):
        if is_disabled:
            return False, "icon-pause"  # now playing -> show pause icon
        return True, "icon-triangle"  # now paused -> show play icon

    @app.callback(
        Output("home-globe-year-slider", "value"),
        Input("home-globe-play-interval", "n_intervals"),
        State("home-globe-year-slider", "value"),
        State("home-globe-year-slider", "min"),
        State("home-globe-year-slider", "max"),
        prevent_initial_call=True,
    )
    def advance_globe_year(n_intervals, current_year, min_year, max_year):
        next_year = current_year + 1
        if next_year > max_year:
            next_year = min_year
        return next_year