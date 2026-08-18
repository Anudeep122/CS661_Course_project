"""
EnergyShift Dash app entry point.
"""

import pandas as pd
import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, State, dcc, html

from src import config
from src.layouts.navbar import make_navbar, TAB_LABELS
from src.layouts.placeholder import make_placeholder
from src.layouts.home import make_home
from src.layouts.tab_4_1_map import make_tab_4_1
from src.layouts.tab_4_2_energy_mix import make_tab_4_2
from src.layouts.tab_gapminder import make_tab_gapminder
from src.layouts.tab_4_5_comparison import make_tab_4_5
from src.layouts.tab_4_6_transition_speed import make_tab_4_6, DEFAULT_MAJOR_ECONOMIES
from src.layouts.tab_4_7_event_analysis import make_tab_4_7
from src.callbacks import callbacks_home 
from src.callbacks import callbacks_4_1
from src.callbacks import callbacks_4_2
from src.callbacks.callbacks_gapminder import register_gapminder_callbacks
from src.callbacks import callbacks_4_5
from src.callbacks import callbacks_4_6
from src.callbacks import callbacks_4_7

# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

df = pd.read_csv(config.VIZ_APP_DATA_PATH)
YEARS = sorted(df["year"].dropna().unique().astype(int).tolist())
COUNTRIES = sorted(df["country"].dropna().unique().tolist())
decade_df = pd.read_csv(config.PROCESSED_DIR / "agg_by_decade.csv")

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY],
    title="EnergyShift",
    suppress_callback_exceptions=True,
)
server = app.server

app.layout = html.Div(
    [
        dcc.Store(id="current-tab", data=None, storage_type="memory"),  # None = home screen
        html.Div(
            [
                html.Div([make_navbar()], className="app-header-full"),
                html.Div(
                    [
                        html.Span("EnergyShift", className="collapsed-brand"),
                        html.Span(id="collapsed-tab-label", className="collapsed-tab-label"),
                    ],
                    className="app-header-collapsed-bar",
                ),
            ],
            className="app-header",
        ),
        html.Div(id="tab-content"),
    ]
)

PLACEHOLDER_META = {}

HOME_CARD_TO_TAB = {
    "home-card-4-2": "tab-4-2",
    "home-card-4-3": "tab-4-3",
    "home-card-4-4": "tab-4-4",
    "home-card-4-5": "tab-4-5",
    "home-card-4-6": "tab-4-6",
    "home-card-4-7": "tab-4-7",
}


@app.callback(
    Output("tab-content", "children"),
    Output("collapsed-tab-label", "children"),
    Input("current-tab", "data"),
)
def render_tab(active_tab):
    if not active_tab:
        content, label = make_home(df, YEARS), "Home"
        direction = "enter-home"
    else:
        label = TAB_LABELS.get(active_tab, "")
        direction = "enter-section"

        if active_tab == "tab-4-1":
            content = make_tab_4_1(YEARS)
        elif active_tab == "tab-4-2":
            content = make_tab_4_2(COUNTRIES, min(YEARS), max(YEARS))
        elif active_tab == "tab-4-3":
            content = make_tab_gapminder(
                id_prefix="gm43",
                section_number="4.3",
                title="Economic Development and Energy Consumption",
                subtitle="Each bubble is a country; size = population, color = region. "
                "Press play to animate through the years.",
                min_year=1990,
                max_year=max(YEARS),
            )
        elif active_tab == "tab-4-4":
            content = make_tab_gapminder(
                id_prefix="gm44",
                section_number="4.4",
                title="Economic Development and Carbon Emissions",
                subtitle="Each bubble is a country; size = population, color = region. "
                "Carbon data is available from 2000 onward.",
                min_year=2000,
                max_year=max(YEARS),
            )
        elif active_tab == "tab-4-5":
            content = make_tab_4_5(COUNTRIES)
        elif active_tab == "tab-4-6":
            content = make_tab_4_6(COUNTRIES, DEFAULT_MAJOR_ECONOMIES)
        elif active_tab == "tab-4-7":
            content = make_tab_4_7(COUNTRIES)
        else:
            section, title, objective = PLACEHOLDER_META[active_tab]
            content = make_placeholder(section, title, objective)

    # Key forces Dash to treat each render as a fresh DOM node so the
    # CSS entrance animation replays every time the tab changes.
    wrapped = html.Div(
        content,
        className=f"tab-content-wrapper {direction}",
        key=active_tab or "home",
    )
    return wrapped, label

@app.callback(
    Output("back-to-home", "style"),
    Input("current-tab", "data"),
)
def toggle_back_button(active_tab):
    if not active_tab:
        return {"display": "none"}
    return {"display": "inline-block"}


# Home button (title bar) and the "EnergyShift" logo both live in the
# header, which is always mounted regardless of which tab is active, so
# they're kept in their own callback.
@app.callback(
    Output("current-tab", "data", allow_duplicate=True),
    Input("brand-home-link", "n_clicks"),
    Input("back-to-home", "n_clicks"),
    prevent_initial_call=True,
)
def go_home(*_):
    ctx = dash.callback_context
    if not ctx.triggered or not ctx.triggered[0]["value"]:
        return dash.no_update
    return None


# These triggers only exist inside the home-page layout (the section
# cards and the globe's double-click target), so they must NOT share a
# callback with header components -- when a non-home tab is rendered,
# Dash can't find these ids and errors out, which was also breaking the
# Home button since it was wired into the same callback.
#
# Because these components are inserted dynamically (rendered by the
# render_tab callback rather than present in the static initial layout),
# Dash fires this callback once when they first mount even though
# prevent_initial_call=True -- with every n_clicks still at 0, it reads
# as if the first Input (globe-dblclick-trigger) had been clicked. Guard
# against that by requiring the actually-triggered value to be truthy.
@app.callback(
    Output("current-tab", "data", allow_duplicate=True),
    Input("globe-dblclick-trigger", "n_clicks"),
    Input("home-card-4-2", "n_clicks"),
    Input("home-card-4-3", "n_clicks"),
    Input("home-card-4-4", "n_clicks"),
    Input("home-card-4-5", "n_clicks"),
    Input("home-card-4-6", "n_clicks"),
    Input("home-card-4-7", "n_clicks"),
    prevent_initial_call=True,
)
def navigate_from_home(*_):
    ctx = dash.callback_context
    if not ctx.triggered or not ctx.triggered[0]["value"]:
        return dash.no_update
    triggered_id = ctx.triggered_id
    if triggered_id == "globe-dblclick-trigger":
        return "tab-4-1"
    return HOME_CARD_TO_TAB.get(triggered_id, dash.no_update)


# The hamburger dropdown lives in the navbar, which -- like the Home
# button -- is always mounted regardless of which tab is active, so its
# items can jump straight to any section from anywhere.
@app.callback(
    Output("current-tab", "data", allow_duplicate=True),
    [Input(f"menu-item-{tab_id}", "n_clicks") for tab_id in TAB_LABELS],
    prevent_initial_call=True,
)
def navigate_from_menu(*_):
    ctx = dash.callback_context
    if not ctx.triggered or not ctx.triggered[0]["value"]:
        return dash.no_update
    return ctx.triggered_id.replace("menu-item-", "")


@app.callback(
    Output("current-tab", "data", allow_duplicate=True),
    Input("nav-prev-btn", "n_clicks"),
    Input("nav-next-btn", "n_clicks"),
    State("current-tab", "data"),
    prevent_initial_call=True,
)
def step_tab(_prev_clicks, _next_clicks, current_tab):
    ctx = dash.callback_context
    if not ctx.triggered or not ctx.triggered[0]["value"]:
        return dash.no_update

    tab_ids = list(TAB_LABELS.keys())
    going_next = ctx.triggered_id == "nav-next-btn"

    if not current_tab:
        return tab_ids[0] if going_next else tab_ids[-1]

    idx = tab_ids.index(current_tab)
    idx = (idx + 1) % len(tab_ids) if going_next else (idx - 1) % len(tab_ids)
    return tab_ids[idx]


# Register callbacks for implemented tabs
callbacks_home.register_callbacks(app, df)
callbacks_4_1.register_callbacks(app, df)
callbacks_4_2.register_callbacks(app, df)
register_gapminder_callbacks(
    app, df, id_prefix="gm43", y_col="energy_per_capita",
    y_label="Energy consumption per capita (kWh)", min_year=1990, max_year=max(YEARS),
)
register_gapminder_callbacks(
    app, df, id_prefix="gm44", y_col="carbon_per_capita",
    y_label="Carbon emissions per capita (t)", min_year=2000, max_year=max(YEARS),
)
callbacks_4_5.register_callbacks(app, df)
callbacks_4_6.register_callbacks(app, decade_df, df)
callbacks_4_7.register_callbacks(app, df)


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)