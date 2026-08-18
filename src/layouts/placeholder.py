"""Generic 'coming soon' placeholder for tabs not yet built by teammates."""

from dash import html
import dash_bootstrap_components as dbc


def make_placeholder(section_number: str, title: str, objective: str) -> html.Div:
    return html.Div(
        dbc.Container(
            [
                html.H3(f"{section_number} {title}", className="mt-4"),
                html.P(objective, className="text-muted"),
                dbc.Alert(
                    "This visualization hasn't been built yet. See "
                    "Section4_Visualization_Roadmap.md for the build plan.",
                    color="secondary",
                    className="mt-3",
                ),
            ],
            fluid=True,
            style={"padding": "2rem"},
        )
    )
