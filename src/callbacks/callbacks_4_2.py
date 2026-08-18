"""Callbacks for Section 4.2: Country-Level Energy Mix Evolution."""

import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, State, html

from src import config

# Same source list/order as the 4.1 donut, so the two tabs read consistently.
MIX_SOURCES = ["coal", "oil", "gas", "nuclear", "hydro", "solar", "wind", "biofuel"]
RENEWABLE_SOURCES = {"hydro", "solar", "wind", "biofuel"}

# Color + label for the residual "unreported" band, kept visually distinct
# (light hatch-like gray) from every real energy source.
OTHER_COLOR = "#d9d9d9"
OTHER_LABEL = "Other / unreported"
OTHER_VALUE = "__other__"


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def _swatch_option(value: str, label: str, color: str) -> dict:
    """
    A dcc.Checklist option whose label is a small colour swatch + text, so
    the sidebar checklist reads like a legend (which it's replacing) instead
    of a plain list of checkboxes with no colour association.
    """
    return {
        "label": html.Span(
            [
                html.Span(
                    style={
                        "display": "inline-block",
                        "width": "10px",
                        "height": "10px",
                        "borderRadius": "2px",
                        "backgroundColor": color,
                        "marginRight": "7px",
                        "flex": "0 0 auto",
                    }
                ),
                html.Span(label, style={"fontSize": "13px"}),
            ],
            style={"display": "flex", "alignItems": "center"},
        ),
        "value": value,
    }


def _present_sources_for_country(df: pd.DataFrame, country: str) -> list[str]:
    """Which sources actually have any real (non-zero) data for this country,
    across its *entire* history -- not just the currently selected year range.
    Keeps the checklist from listing a source a country has never reported
    (e.g. nuclear for a country with no nuclear plants)."""
    sub = df[df["country"] == country]
    present = []
    for s in MIX_SOURCES:
        col = f"{s}_share_elec"
        if col in sub.columns and sub[col].fillna(0).abs().sum() > 0:
            present.append(s)
    return present


def _safe(row, col) -> float:
    v = row.get(col)
    return 0.0 if pd.isna(v) else float(v)


def _build_quick_inference(sub: pd.DataFrame, present_sources: list[str]) -> html.Ul:
    """Two-to-three line, plain-English summary of the currently selected
    country/year range: who leads, how renewables have moved, and the
    single biggest mover -- deliberately brief, the detailed breakdown
    lives in the collapsible panel below it."""
    first, last = sub.iloc[0], sub.iloc[-1]
    start_year, end_year = int(first["year"]), int(last["year"])

    rows = []

    # Leading source in the most recent year in range.
    latest_shares = {
        s: last.get(f"{s}_share_elec")
        for s in present_sources
        if pd.notna(last.get(f"{s}_share_elec"))
    }
    if latest_shares:
        lead_source, lead_value = max(latest_shares.items(), key=lambda kv: kv[1])
        rows.append(f"{lead_source.capitalize()} leads in {end_year} at {lead_value:.1f}%.")

    # Renewable share, start of range -> end of range.
    renew_cols = [f"{s}_share_elec" for s in present_sources if s in RENEWABLE_SOURCES]
    if renew_cols:
        renew_start = sum(_safe(first, c) for c in renew_cols)
        renew_end = sum(_safe(last, c) for c in renew_cols)
        arrow = "up" if renew_end >= renew_start else "down"
        rows.append(
            f"Renewables (hydro+solar+wind+biofuel) {arrow} from {renew_start:.1f}% "
            f"({start_year}) to {renew_end:.1f}% ({end_year})."
        )

    # Single biggest mover, by absolute percentage-point change.
    deltas = {}
    for s in present_sources:
        col = f"{s}_share_elec"
        v0, v1 = first.get(col), last.get(col)
        if pd.notna(v0) and pd.notna(v1):
            deltas[s] = v1 - v0
    if deltas and start_year != end_year:
        s, d = max(deltas.items(), key=lambda kv: abs(kv[1]))
        arrow = "\u2191" if d >= 0 else "\u2193"
        rows.append(f"Biggest mover: {s.capitalize()} {arrow} {abs(d):.1f} pts over the period.")

    if not rows:
        rows = ["Not enough data in this range to summarize."]

    return html.Ul(
        [html.Li(r, style={"marginBottom": "4px"}) for r in rows],
        style={"paddingLeft": "18px", "marginBottom": 0, "color": "#374151"},
    )


def _trend_word(delta: float, flat_threshold: float = 1.0) -> str:
    if delta > flat_threshold:
        return "risen"
    if delta < -flat_threshold:
        return "fallen"
    return "stayed roughly flat"


def _build_detailed_inference(sub: pd.DataFrame, present_sources: list[str], country: str) -> html.Ul:
    """A short bulleted list of what the data actually means -- overall
    trajectory, how the renewable mix has shifted internally, when new
    sources emerged, whether the mix has diversified, and the single
    biggest mover. Kept brief on purpose: each bullet is one sentence,
    numbers used only as supporting evidence."""
    first, last = sub.iloc[0], sub.iloc[-1]
    start_year, end_year = int(first["year"]), int(last["year"])

    bullets: list[str] = []

    # --- Overall fossil vs. renewable trajectory --------------------------
    fossil_sources = [s for s in present_sources if s not in RENEWABLE_SOURCES]
    renew_sources = [s for s in present_sources if s in RENEWABLE_SOURCES]
    fossil_series = sub[[f"{s}_share_elec" for s in fossil_sources]].fillna(0).sum(axis=1) if fossil_sources else None
    renew_series = sub[[f"{s}_share_elec" for s in renew_sources]].fillna(0).sum(axis=1) if renew_sources else None

    if fossil_series is not None and renew_series is not None:
        fossil_start, fossil_end = fossil_series.iloc[0], fossil_series.iloc[-1]
        renew_start, renew_end = renew_series.iloc[0], renew_series.iloc[-1]
        bullets.append(
            f"Fossil {_trend_word(fossil_end - fossil_start)} from {fossil_start:.1f}% to {fossil_end:.1f}%; "
            f"renewables {_trend_word(renew_end - renew_start)} from {renew_start:.1f}% to {renew_end:.1f}% "
            f"({start_year}\u2013{end_year})."
        )

    # --- Composition shift within renewables (hydro handing off to solar/wind) ---
    if "hydro" in present_sources and any(s in present_sources for s in ("solar", "wind")):
        hydro_start = _safe(first, "hydro_share_elec")
        hydro_end = _safe(last, "hydro_share_elec")
        new_renew_end = sum(_safe(last, f"{s}_share_elec") for s in ("solar", "wind") if s in present_sources)
        if hydro_start - hydro_end > 2 and new_renew_end > 1:
            bullets.append(
                f"A hand-off, not a retreat: hydro fell {hydro_start - hydro_end:.1f} pts while solar+wind "
                f"grew to {new_renew_end:.1f}%."
            )

    # --- Emergence of solar / wind, merged into one bullet -----------------
    emergences = []
    for src, label in (("solar", "Solar"), ("wind", "Wind")):
        if src not in present_sources:
            continue
        col = f"{src}_share_elec"
        emerged = sub[sub[col].fillna(0) > 0.5]
        end_val = _safe(last, col)
        if not emerged.empty and end_val > 1 and int(emerged["year"].iloc[0]) > start_year:
            emergences.append((label, int(emerged["year"].iloc[0]), end_val))
    if emergences:
        parts = [f"{label} (from {yr}, now {val:.1f}%)" for label, yr, val in emergences]
        bullets.append(f"Newly emerged: {' and '.join(parts)}.")

    # --- Diversification of the mix --------------------------------------
    def _diversity_count(row, threshold: float = 5.0) -> int:
        return sum(1 for s in present_sources if _safe(row, f"{s}_share_elec") >= threshold)

    div_start, div_end = _diversity_count(first), _diversity_count(last)
    if div_end != div_start:
        direction = "more diversified" if div_end > div_start else "more concentrated"
        bullets.append(f"Mix is {direction}: {div_start} source(s) \u2265 5% in {start_year} vs {div_end} in {end_year}.")

    # --- Sharpest single-year swing (year-over-year, not net change --
    # deliberately different from Quick Take's cumulative "biggest mover") ---
    sharpest = None  # (source, year, delta)
    for s in present_sources:
        col = f"{s}_share_elec"
        yoy = sub[col].diff()
        if yoy.notna().any():
            idx = yoy.abs().idxmax()
            d = yoy.loc[idx]
            if pd.notna(d) and (sharpest is None or abs(d) > abs(sharpest[2])):
                sharpest = (s, int(sub.loc[idx, "year"]), d)
    if sharpest:
        s, yr, d = sharpest
        kind = "jump" if d >= 0 else "drop"
        bullets.append(f"Sharpest single-year {kind}: {s.capitalize()} in {yr} ({d:+.1f} pts vs. the year before).")

    # --- Concentration among the top two sources -------------------------
    def _top2_share(row) -> float:
        vals = sorted((_safe(row, f"{s}_share_elec") for s in present_sources), reverse=True)
        return sum(vals[:2])

    top2_start, top2_end = _top2_share(first), _top2_share(last)
    if abs(top2_end - top2_start) > 1:
        direction = "more concentrated" if top2_end > top2_start else "less concentrated"
        bullets.append(
            f"Top two sources now supply {top2_end:.1f}% of generation ({direction} than {top2_start:.1f}% "
            f"in {start_year})."
        )
    else:
        bullets.append(f"Top two sources still supply {top2_end:.1f}% of generation -- concentration is largely unchanged.")

    if not bullets:
        bullets = ["Not enough data across this range to summarize."]

    return html.Ul(
        [html.Li(b, style={"marginBottom": "8px", "lineHeight": "1.55"}) for b in bullets],
        style={"paddingLeft": "20px", "marginBottom": 0, "fontSize": "13.5px", "color": "#374151"},
    )


def _empty_figure(country: str, start_year: int, end_year: int) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(
        title=f"{country}: Electricity Generation Mix, {start_year}\u2013{end_year}",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        margin=dict(l=40, r=20, t=60, b=40),
        annotations=[
            dict(
                text=f"No electricity-mix data available for {country} in this range.",
                showarrow=False,
                font=dict(size=14, color="#888"),
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
            )
        ],
    )
    return fig


def register_callbacks(app, df: pd.DataFrame):
    @app.callback(
        Output("mix-source-checklist", "options"),
        Output("mix-source-checklist", "value"),
        Input("mix-country-dropdown", "value"),
    )
    def update_source_checklist(country):
        present = _present_sources_for_country(df, country)
        options = [
            _swatch_option(s, s.capitalize(), config.ENERGY_SOURCE_COLORS.get(s, "#999"))
            for s in present
        ]
        options.append(_swatch_option(OTHER_VALUE, OTHER_LABEL, OTHER_COLOR))
        # Everything checked by default whenever the country changes.
        value = present + [OTHER_VALUE]
        return options, value

    @app.callback(
        Output("mix-detail-modal", "is_open"),
        Input("mix-detail-toggle", "n_clicks"),
        State("mix-detail-modal", "is_open"),
    )
    def toggle_detail(n_clicks, is_open):
        if not n_clicks:
            return is_open
        return not is_open

    @app.callback(
        Output("mix-custom-tooltip", "children"),
        Output("mix-custom-tooltip", "style"),
        Input("energy-mix-area", "hoverData"),
    )
    def update_mix_tooltip(hover_data):
        hidden = {"display": "none"}
        if not hover_data or not hover_data.get("points"):
            return None, hidden

        # hovermode="x unified" means every visible trace reports its point
        # at the hovered year in one event -- rebuild that same "all sources,
        # one year" list here, just as real HTML instead of Plotly's native
        # (non-roundable) box.
        points = [p for p in hover_data["points"] if isinstance(p.get("customdata"), (list, tuple))]
        if not points:
            return None, hidden
        points.sort(key=lambda p: p.get("y", 0), reverse=True)  # biggest share first

        year = points[0].get("x")
        rows = [
            html.Div(
                [
                    html.Span(
                        style={
                            "display": "inline-block",
                            "width": "9px",
                            "height": "9px",
                            "borderRadius": "2px",
                            "backgroundColor": p["customdata"][1],
                            "marginRight": "7px",
                            "flex": "0 0 auto",
                        }
                    ),
                    html.Span(p["customdata"][0], style={"color": "#374151"}),
                    html.Span(
                        f"{p['y']:.1f}%",
                        style={"marginLeft": "auto", "fontWeight": "700", "color": "#111827", "paddingLeft": "14px"},
                    ),
                ],
                style={"display": "flex", "alignItems": "center", "padding": "2px 0"},
            )
            for p in points
            if p.get("y") is not None
        ]
        if not rows:
            return None, hidden

        bbox = points[0].get("bbox") or {}
        left = bbox.get("x1", 0) + 10
        top = max(bbox.get("y0", 0) - 8, 0)

        style = {
            "display": "block",
            "position": "absolute",
            "left": f"{left}px",
            "top": f"{top}px",
            "zIndex": 1000,
            "pointerEvents": "none",
            "background": "white",
            "borderRadius": "12px",
            "boxShadow": "0 8px 22px rgba(15,23,42,0.18)",
            "border": "1px solid #e5e7eb",
            "padding": "10px 14px",
            "minWidth": "190px",
            "fontFamily": "Segoe UI, Arial, sans-serif",
            "fontSize": "12.5px",
        }
        header = html.Div(
            str(int(year)),
            style={
                "fontWeight": "700",
                "fontSize": "13.5px",
                "color": "#111827",
                "marginBottom": "6px",
                "borderBottom": "1px solid #f1f5f9",
                "paddingBottom": "4px",
            },
        )
        return html.Div([header, *rows]), style

    @app.callback(
        Output("energy-mix-area", "figure"),
        Output("mix-quick-inference", "children"),
        Output("mix-detailed-inference", "children"),
        Input("mix-country-dropdown", "value"),
        Input("mix-year-range", "value"),
        Input("mix-source-checklist", "value"),
    )
    def update_area_chart(country, year_range, selected_sources):
        selected_sources = set(selected_sources or [])
        start_year, end_year = year_range
        sub = df[
            (df["country"] == country) & (df["year"].between(start_year, end_year))
        ].sort_values("year")

        present_sources = [s for s in MIX_SOURCES if f"{s}_share_elec" in sub.columns]
        source_cols = [f"{s}_share_elec" for s in present_sources]

        if sub.empty or sub[source_cols].dropna(how="all").empty:
            fig = _empty_figure(country, start_year, end_year)
            empty_msg = html.Div(
                "No data available for this selection.",
                style={"fontSize": "12.5px", "color": "#9ca3af", "fontStyle": "italic"},
            )
            return fig, empty_msg, empty_msg

        # Known sources rarely sum to exactly 100 (missing sub-source
        # reporting, rounding, "other renewables" not broken out). Rather
        # than let the stack silently fall short of the 100% axis line
        # -- which reads as a rendering bug -- fill the remainder with an
        # explicit "Other / unreported" band so the top of the stack
        # always lands on 100.
        known_sum = sub[source_cols].fillna(0).sum(axis=1)
        remainder = (100 - known_sum).clip(lower=0)
        show_other = remainder.max() > 0.5

        fig = go.Figure()
        for source, col in zip(present_sources, source_cols):
            color = config.ENERGY_SOURCE_COLORS.get(source, "#999")
            fig.add_trace(
                go.Scatter(
                    x=sub["year"],
                    y=sub[col],
                    name=source.capitalize(),
                    mode="lines",
                    stackgroup="mix",
                    line=dict(width=0.5, color=color),
                    fillcolor=color,
                    # Native hover (plain SVG, no rounded corners/shadow) is
                    # turned off -- the custom-tooltip callback below builds
                    # an actual rounded HTML card from hoverData instead.
                    # hoverinfo="none" still lets the hover *event* fire (Dash
                    # hoverData isn't gated on it), it just suppresses the
                    # native box's content.
                    hoverinfo="none",
                    hovertemplate=None,
                    customdata=[[source.capitalize(), color]] * len(sub),
                    # The on-chart legend is gone (replaced by the checklist
                    # in the sidebar) -- visibility is now driven directly by
                    # that checklist's selection instead of legend clicks.
                    visible=source in selected_sources,
                )
            )

        if show_other:
            fig.add_trace(
                go.Scatter(
                    x=sub["year"],
                    y=remainder,
                    name=OTHER_LABEL,
                    mode="lines",
                    stackgroup="mix",
                    line=dict(width=0.5, color=OTHER_COLOR),
                    fillcolor=OTHER_COLOR,
                    hoverinfo="none",
                    hovertemplate=None,
                    customdata=[[OTHER_LABEL, OTHER_COLOR]] * len(sub),
                    visible=OTHER_VALUE in selected_sources,
                )
            )

        fig.update_layout(
            title=f"{country}: Electricity Generation Mix, {start_year}\u2013{end_year}",
            xaxis_title="Year",
            yaxis_title="Share of electricity generation (%)",
            yaxis=dict(range=[0, 100]),
            # Kept in "x unified" mode (rather than plain "x") purely so
            # Dash's hoverData reports every visible trace's value at the
            # hovered year in one event -- exactly what the custom tooltip
            # below needs to rebuild the same "all sources at this year"
            # card, just as a real rounded/shadowed HTML div instead of
            # Plotly's native box.
            hovermode="x unified",
            # Legend replaced by the sidebar checklist, which now also
            # controls trace visibility -- so the plot itself no longer
            # needs to reserve space for one along the bottom, letting it
            # sit closer to the left/top of its column.
            showlegend=False,
            margin=dict(l=55, r=15, t=50, b=40),
        )
        # The vertical "which year am I on" guide line is now driven by an
        # explicit axis spike rather than the native unified hover box (which
        # is fully suppressed above) -- so hovering still shows a clear
        # marker of the hovered year even though the box itself is custom.
        fig.update_xaxes(
            showspikes=True,
            spikemode="across",
            spikesnap="cursor",
            spikedash="dot",
            spikethickness=1,
            spikecolor="#9ca3af",
        )

        quick = _build_quick_inference(sub, present_sources)
        detail = _build_detailed_inference(sub, present_sources, country)
        return fig, quick, detail
