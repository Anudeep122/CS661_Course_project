"""Shared navbar (brand, Home button, tagline), used by app.py above the tab content."""

from dash import html
import dash_bootstrap_components as dbc

TAB_LABELS = {
    "tab-4-1": "Global Adoption Map",
    "tab-4-2": "Energy Mix Evolution",
    "tab-4-3": "GDP vs Energy Use",
    "tab-4-4": "GDP vs Emissions",
    "tab-4-5": "Cross Country Trends",
    "tab-4-6": "Transition Speed",
    "tab-4-7": "Event Impact Analysis",
}


def make_navbar() -> dbc.Navbar:
    return dbc.Navbar(
        dbc.Container(
            [
                html.Div(
                    [
                        dbc.Button(
                            "Home",
                            id="back-to-home",
                            n_clicks=0,
                            size="sm",
                            className="back-home-btn",
                            style={"display": "none"},
                        ),
                        html.Div(
                            [
                                html.Button(
                                    id="nav-prev-btn",
                                    n_clicks=0,
                                    title="Previous section",
                                    className="nav-step-btn nav-step-btn--prev",
                                ),
                                html.Button(
                                    id="nav-next-btn",
                                    n_clicks=0,
                                    title="Next section",
                                    className="nav-step-btn nav-step-btn--next",
                                ),
                            ],
                            className="nav-step-group",
                        ),
                        html.Span(
                            "EnergyShift",
                            id="brand-home-link",
                            className="navbar-brand-custom",
                            style={"fontWeight": "700", "fontSize": "1.4rem", "color": "white"},
                        ),
                    ],
                    className="navbar-left-group",
                    style={"display": "flex", "alignItems": "center", "gap": "18px"},
                ),
                html.Div(
                    [html.Span("\u2192", className="nav-arrow") for _ in range(3)],
                    className="nav-transition-arrows",
                ),
                html.Div(
                    [
                        html.Span(
                            "Visual Analytics of Global Energy Transition Pathways",
                            style={"color": "#c9d6df", "fontSize": "1.15rem", "fontWeight": "500"},
                        ),
                        html.Div(
                            [
                                html.Div(
                                    [
                                        html.Span(
                                            className="hamburger-bar",
                                            style={
                                                "display": "block",
                                                "width": "100%",
                                                "height": "2px",
                                                "borderRadius": "2px",
                                                "background": "#ffffff",
                                            },
                                        )
                                        for _ in range(3)
                                    ],
                                    className="hamburger-icon",
                                    style={
                                        "display": "flex",
                                        "flexDirection": "column",
                                        "justifyContent": "center",
                                        "gap": "5px",
                                        "width": "34px",
                                        "height": "34px",
                                        "padding": "8px 6px",
                                        "cursor": "pointer",
                                        "borderRadius": "8px",
                                        "boxSizing": "border-box",
                                    },
                                ),
                                html.Div(
                                    html.Div(
                                        [
                                            html.Div(
                                                label,
                                                id=f"menu-item-{tab_id}",
                                                n_clicks=0,
                                                className="nav-menu-item",
                                                style={
                                                    "padding": "10px 14px",
                                                    "borderRadius": "10px",
                                                    "fontWeight": "600",
                                                    "fontSize": "0.92rem",
                                                    "color": "#0b3d2e",
                                                    "cursor": "pointer",
                                                    "whiteSpace": "nowrap",
                                                },
                                            )
                                            for tab_id, label in TAB_LABELS.items()
                                        ],
                                        className="nav-menu-dropdown-inner",
                                        style={
                                            "background": "#ffffff",
                                            "borderRadius": "16px",
                                            "boxShadow": "0 12px 32px rgba(0, 0, 0, 0.2)",
                                            "padding": "10px",
                                            "minWidth": "260px",
                                        },
                                    ),
                                    className="nav-menu-dropdown",
                                    style={
                                        "position": "absolute",
                                        "top": "100%",
                                        "right": "0",
                                        "paddingTop": "10px",
                                        "opacity": "0",
                                        "visibility": "hidden",
                                        "transform": "translateY(-6px)",
                                        "transition": "opacity 0.22s ease, transform 0.22s ease, visibility 0.22s",
                                        "zIndex": "9999",
                                    },
                                ),
                            ],
                            className="nav-menu-wrapper",
                            style={"position": "relative", "display": "flex", "alignItems": "center"},
                        ),
                    ],
                    className="navbar-right-group",
                    style={"display": "flex", "alignItems": "center", "gap": "22px"},
                ),
            ],
            fluid=True,
            style={
                "display": "flex",
                "justifyContent": "space-between",
                "alignItems": "center",
                "position": "relative",
            },
        ),
        color="#0b3d2e",
        dark=True,
        className="app-navbar-bg",
        style={"marginBottom": "0"},
    )