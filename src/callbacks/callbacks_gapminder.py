"""
Reusable callbacks for a Gapminder-style animated scatter plot.

register_gapminder_callbacks() is called once per tab (4.3, 4.4) with a
different id_prefix and y_column -- the two tabs are structurally identical,
just plotting a different metric against GDP per capita.
"""

import math

import pandas as pd
import plotly.express as px
from dash import Input, Output, html

from src import config

# Frame duration (ms) for each speed setting on the play button / slider.
SPEED_DURATIONS = {"slow": 1200, "normal": 600, "fast": 250}

# Matches Plotly Express's default qualitative color sequence, in the same
# order as config.CONTINENT_ORDER (which is what category_orders uses below)
# -- so the custom tooltip's accent color always matches that region's
# actual bubble/legend color.
_CONTINENT_COLORS = dict(
    zip(
        config.CONTINENT_ORDER,
        ["#636EFA", "#EF553B", "#00CC96", "#AB63FA", "#FFA15A", "#19D3F3"],
    )
)

# ISO alpha-3 -> alpha-2, used to build the flag image URL for the
# highlighted-country trail's endpoint (flagcdn.com serves flags by
# lowercase alpha-2 code). A real PNG image renders identically everywhere,
# unlike flag *emoji*, which fall back to plain letters on platforms without
# a flag-emoji font (e.g. Windows).
_ISO3_TO_ISO2 = {
    "ABW": "AW", "AFG": "AF", "AGO": "AO", "ALB": "AL", "ARE": "AE", "ARG": "AR", "ARM": "AM",
    "ASM": "AS", "ATG": "AG", "AUS": "AU", "AUT": "AT", "AZE": "AZ", "BDI": "BI", "BEL": "BE",
    "BEN": "BJ", "BFA": "BF", "BGD": "BD", "BGR": "BG", "BHR": "BH", "BHS": "BS", "BIH": "BA",
    "BLR": "BY", "BLZ": "BZ", "BMU": "BM", "BOL": "BO", "BRA": "BR", "BRB": "BB", "BRN": "BN",
    "BTN": "BT", "BWA": "BW", "CAF": "CF", "CAN": "CA", "CHE": "CH", "CHL": "CL", "CHN": "CN",
    "CIV": "CI", "CMR": "CM", "COD": "CD", "COG": "CG", "COK": "CK", "COL": "CO", "COM": "KM",
    "CPV": "CV", "CRI": "CR", "CUB": "CU", "CUW": "CW", "CYM": "KY", "CYP": "CY", "CZE": "CZ",
    "DEU": "DE", "DJI": "DJ", "DMA": "DM", "DNK": "DK", "DOM": "DO", "DZA": "DZ", "ECU": "EC",
    "EGY": "EG", "ERI": "ER", "ESH": "EH", "ESP": "ES", "EST": "EE", "ETH": "ET", "FIN": "FI",
    "FJI": "FJ", "FLK": "FK", "FRA": "FR", "FRO": "FO", "FSM": "FM", "GAB": "GA", "GBR": "GB",
    "GEO": "GE", "GHA": "GH", "GIB": "GI", "GIN": "GN", "GLP": "GP", "GMB": "GM", "GNB": "GW",
    "GNQ": "GQ", "GRC": "GR", "GRD": "GD", "GRL": "GL", "GTM": "GT", "GUF": "GF", "GUM": "GU",
    "GUY": "GY", "HKG": "HK", "HND": "HN", "HRV": "HR", "HTI": "HT", "HUN": "HU", "IDN": "ID",
    "IND": "IN", "IRL": "IE", "IRN": "IR", "IRQ": "IQ", "ISL": "IS", "ISR": "IL", "ITA": "IT",
    "JAM": "JM", "JOR": "JO", "JPN": "JP", "KAZ": "KZ", "KEN": "KE", "KGZ": "KG", "KHM": "KH",
    "KIR": "KI", "KNA": "KN", "KOR": "KR", "KWT": "KW", "LAO": "LA", "LBN": "LB", "LBR": "LR",
    "LBY": "LY", "LCA": "LC", "LKA": "LK", "LSO": "LS", "LTU": "LT", "LUX": "LU", "LVA": "LV",
    "MAC": "MO", "MAR": "MA", "MDA": "MD", "MDG": "MG", "MDV": "MV", "MEX": "MX", "MKD": "MK",
    "MLI": "ML", "MLT": "MT", "MMR": "MM", "MNE": "ME", "MNG": "MN", "MNP": "MP", "MOZ": "MZ",
    "MRT": "MR", "MSR": "MS", "MTQ": "MQ", "MUS": "MU", "MWI": "MW", "MYS": "MY", "NAM": "NA",
    "NCL": "NC", "NER": "NE", "NGA": "NG", "NIC": "NI", "NIU": "NU", "NLD": "NL", "NOR": "NO",
    "NPL": "NP", "NRU": "NR", "NZL": "NZ", "OMN": "OM", "PAK": "PK", "PAN": "PA", "PER": "PE",
    "PHL": "PH", "PNG": "PG", "POL": "PL", "PRI": "PR", "PRK": "KP", "PRT": "PT", "PRY": "PY",
    "PSE": "PS", "PYF": "PF", "QAT": "QA", "REU": "RE", "ROU": "RO", "RUS": "RU", "RWA": "RW",
    "SAU": "SA", "SDN": "SD", "SEN": "SN", "SGP": "SG", "SHN": "SH", "SLB": "SB", "SLE": "SL",
    "SLV": "SV", "SOM": "SO", "SPM": "PM", "SRB": "RS", "SSD": "SS", "STP": "ST", "SUR": "SR",
    "SVK": "SK", "SVN": "SI", "SWE": "SE", "SWZ": "SZ", "SYC": "SC", "SYR": "SY", "TCA": "TC",
    "TCD": "TD", "TGO": "TG", "THA": "TH", "TJK": "TJ", "TKM": "TM", "TLS": "TL", "TON": "TO",
    "TTO": "TT", "TUN": "TN", "TUR": "TR", "TUV": "TV", "TWN": "TW", "TZA": "TZ", "UGA": "UG",
    "UKR": "UA", "URY": "UY", "USA": "US", "UZB": "UZ", "VCT": "VC", "VEN": "VE", "VGB": "VG",
    "VIR": "VI", "VNM": "VN", "VUT": "VU", "WSM": "WS", "YEM": "YE", "ZAF": "ZA", "ZMB": "ZM",
    "ZWE": "ZW",
}


def _flag_image_url(iso3: str | None) -> str | None:
    """flagcdn.com URL for a small flag PNG, given an ISO alpha-3 code."""
    if not iso3:
        return None
    iso2 = _ISO3_TO_ISO2.get(str(iso3).upper())
    if not iso2:
        return None
    return f"https://flagcdn.com/w40/{iso2.lower()}.png"


# Some y-axis labels arrive with terse unit abbreviations in parentheses
# (e.g. "Carbon emissions per capita (t)"), which reads as unclear/ambiguous
# at a glance. Expand known abbreviations to their full word so the axis
# title is unambiguous without needing extra space.
_UNIT_ABBREVIATIONS = {
    "(t)": "(tonnes)",
    "(kg)": "(kilograms)",
    "(kwh)": "(kWh)",
}


def _expand_unit_label(label: str) -> str:
    for abbrev, full in _UNIT_ABBREVIATIONS.items():
        if label.lower().endswith(abbrev.lower()):
            return label[: -len(abbrev)] + full
    return label


def _human_format(n: float) -> str:
    """Compact human-readable number: 1_400_000_000 -> '1.4B'."""
    if pd.isna(n):
        return "N/A"
    n = float(n)
    sign = "-" if n < 0 else ""
    n = abs(n)
    for div, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if n >= div:
            return f"{sign}{n / div:.2f}{suffix}"
    return f"{sign}{n:.0f}"


def register_gapminder_callbacks(
    app,
    df: pd.DataFrame,
    id_prefix: str,
    y_col: str,
    y_label: str,
    min_year: int,
    max_year: int,
):
    # Pre-filter once: rows missing any field the chart needs can't be plotted
    # in any frame anyway, so drop them up front rather than per-callback.
    base = df.dropna(
        subset=["gdp_per_capita", y_col, "population", "continent", "year"]
    ).copy()
    base = base[base["gdp_per_capita"] > 0]  # log-x axis requires positive values
    base = base[base[y_col] > 0]  # log-y axis requires positive values too
    # Respect the min_year/max_year window the tab was configured with
    # (previously accepted but silently ignored -- e.g. 4.3 claimed a
    # 1990+ window but the slider still went back to 1965).
    base = base[(base["year"] >= min_year) & (base["year"] <= max_year)]

    # Some recent years have much sparser coverage than the rest of the series
    # (e.g. GDP figures for the latest year often aren't published for every
    # country yet), which makes the final animation frame look like data is
    # missing/broken rather than genuinely being incomplete. Trim any trailing
    # year(s) whose country coverage drops well below the historical norm so
    # the animation ends on a frame that's actually representative.
    year_counts = base.groupby("year").size()
    if not year_counts.empty:
        full_coverage_years = year_counts[year_counts >= 0.85 * year_counts.max()]
        if not full_coverage_years.empty:
            effective_max_year = full_coverage_years.index.max()
            base = base[base["year"] <= effective_max_year]

    # Pre-compute display helpers used in every frame's hover text.
    base["population_fmt"] = base["population"].apply(_human_format)
    base["gdp_fmt"] = base["gdp_per_capita"].apply(lambda v: f"${v:,.0f}")
    base["y_fmt"] = base[y_col].apply(lambda v: f"{v:,.0f}")
    if "iso_code" not in base.columns:
        base["iso_code"] = None

    @app.callback(
        Output(f"{id_prefix}-highlight-country", "options"),
        Input(f"{id_prefix}-region-filter", "value"),
    )
    def update_country_options(regions):
        regions = regions or config.CONTINENT_ORDER
        countries = sorted(base[base["continent"].isin(regions)]["country"].unique())
        return [{"label": c, "value": c} for c in countries]

    @app.callback(
        Output(f"{id_prefix}-scatter", "figure"),
        Input(f"{id_prefix}-region-filter", "value"),
        Input(f"{id_prefix}-highlight-country", "value"),
        Input(f"{id_prefix}-speed", "value"),
        Input(f"{id_prefix}-scale", "value"),
    )
    def update_scatter(regions, highlight_country, speed, scale_mode):
        y_label_display = _expand_unit_label(y_label)
        regions = regions or config.CONTINENT_ORDER
        sub = base[base["continent"].isin(regions)].sort_values("year")
        frame_duration = SPEED_DURATIONS.get(speed, SPEED_DURATIONS["normal"])
        use_log = (scale_mode or "log") == "log"

        # Compute the axis range from whatever data is actually on screen for
        # the current region/country selection (not the whole 165-country
        # dataset) -- so picking e.g. just "Africa" tightens the range
        # instead of leaving most of the plot empty because Qatar or the US
        # is still setting the scale from off-screen. Highlighted-country
        # points are already guaranteed to be inside `sub` since the
        # highlight dropdown's options are themselves filtered by region.
        range_source = sub if not sub.empty else base
        x_min = range_source["gdp_per_capita"].min()
        y_min = range_source[y_col].min()
        # Cap BOTH the log and linear ranges at the 97th percentile of the
        # current selection. This matters even for linear mode because the
        # range has to stay fixed across every animation frame (1990-2024),
        # so a single outlier country/year -- e.g. Qatar's energy spike in
        # the 2000s-2010s -- was still stretching the axis wide open even
        # while viewing the 1990 frame where nothing comes close to it.
        # Capping means ~3% of points can sit at/past the edge of the
        # visible area in their peak year, which is the same trade-off log
        # mode already makes, and is far better than 97% of the animation's
        # frames being squashed into a sliver to accommodate one country's
        # one-time spike.
        x_cap = range_source["gdp_per_capita"].quantile(0.97)
        y_cap = range_source[y_col].quantile(0.97)

        # IMPORTANT: with log_x/log_y=True, Plotly Express takes range_x/
        # range_y in raw data units and log-transforms them internally --
        # passing already-log10'd values here double-logs them and squashes
        # every point into an invisible sliver near the axis origin.
        log_range_x = [x_min * 0.85, x_cap * 1.15]
        log_range_y = [y_min * 0.85, y_cap * 1.35]
        # Linear range: start at 0, extend a bit past the 97th-percentile
        # cap of the *current* selection -- so switching regions or
        # highlighting a country still tightens the view, and a rare extreme
        # outlier no longer dictates the scale for the whole animation.
        linear_range_x = [0, x_cap * 1.15]
        linear_range_y = [0, y_cap * 1.15]

        fig = px.scatter(
            sub,
            x="gdp_per_capita",
            y=y_col,
            animation_frame="year",
            animation_group="country",
            size="population",
            color="continent",
            hover_name="country",
            custom_data=["population_fmt", "gdp_fmt", "y_fmt", "iso_code", "continent"],
            log_x=use_log,
            log_y=use_log,
            size_max=55,
            opacity=0.85,
            category_orders={"continent": config.CONTINENT_ORDER},
            range_x=log_range_x if use_log else linear_range_x,
            range_y=log_range_y if use_log else linear_range_y,
            labels={"gdp_per_capita": "GDP per capita ($)", y_col: y_label_display, "continent": "Region"},
        )

        fig.update_traces(
            selector=dict(mode="markers"),
            # sizemin keeps small-population countries from shrinking down to
            # an invisible speck -- every bubble stays at least a few pixels
            # across regardless of population, while big countries still
            # scale up normally.
            marker=dict(line=dict(width=0.5, color="white"), sizemin=4),
            # Native Plotly hover is plain SVG text and can't show a flag
            # image or richer card styling, so it's turned off here in favor
            # of the custom-tooltip callback below, which builds an actual
            # HTML card (with a real flag <img>) positioned via hoverData.
            hoverinfo="none",
            hovertemplate=None,
        )

        # Highlight a specific country with its full trajectory across all
        # years: a solid black dotted trail with solid black dot markers at
        # every year, plus a small real flag image (not emoji -- those fall
        # back to plain letters on platforms without a flag-emoji font, e.g.
        # Windows) marking the current/latest position.
        if highlight_country:
            path = sub[sub["country"] == highlight_country].sort_values("year")
            if not path.empty:
                fig.add_scatter(
                    x=path["gdp_per_capita"],
                    y=path[y_col],
                    mode="lines+markers",
                    name=highlight_country,
                    line=dict(color="rgba(20,20,20,0.55)", width=1.5, dash="dot"),
                    marker=dict(size=7, color="black", line=dict(width=0.5, color="white")),
                    customdata=path["year"].astype(str),
                    hovertemplate=(
                        f"<b>{highlight_country}</b><br>"
                        "Year: %{customdata}<br>"
                        "GDP per capita: $%{x:,.0f}<br>"
                        f"{y_label_display}: " + "%{y:,.0f}<extra></extra>"
                    ),
                    showlegend=True,
                )
                # Small black dot at the latest plotted year as a hover
                # anchor (layout images below can't carry hover text).
                latest = path.iloc[-1]
                fig.add_scatter(
                    x=[latest["gdp_per_capita"]],
                    y=[latest[y_col]],
                    mode="markers",
                    marker=dict(size=9, color="black", line=dict(width=1, color="white")),
                    showlegend=False,
                    hoverinfo="skip",
                )

                # A small real flag image marks the current/latest position.
                # Positioned via axis-domain fractions (0-1) rather than raw
                # data coordinates: on a log axis, sizing an image directly
                # in data units distorts badly depending on where the point
                # falls, whereas a domain-fraction position + fixed domain-
                # fraction size stays a consistent on-screen size everywhere.
                iso3 = (
                    path["iso_code"].dropna().iloc[0]
                    if "iso_code" in path and path["iso_code"].notna().any()
                    else None
                )
                flag_url = _flag_image_url(iso3)
                if flag_url:
                    active_range_x = log_range_x if use_log else linear_range_x
                    active_range_y = log_range_y if use_log else linear_range_y
                    if use_log:
                        frac_x = (math.log10(latest["gdp_per_capita"]) - math.log10(active_range_x[0])) / (
                            math.log10(active_range_x[1]) - math.log10(active_range_x[0])
                        )
                        frac_y = (math.log10(latest[y_col]) - math.log10(active_range_y[0])) / (
                            math.log10(active_range_y[1]) - math.log10(active_range_y[0])
                        )
                    else:
                        frac_x = (latest["gdp_per_capita"] - active_range_x[0]) / (
                            active_range_x[1] - active_range_x[0]
                        )
                        frac_y = (latest[y_col] - active_range_y[0]) / (active_range_y[1] - active_range_y[0])
                    frac_x = min(max(frac_x, 0), 1)
                    frac_y = min(max(frac_y, 0), 1)

                    fig.add_layout_image(
                        dict(
                            source=flag_url,
                            xref="x domain",
                            yref="y domain",
                            x=frac_x,
                            y=frac_y,
                            xanchor="left",
                            yanchor="bottom",
                            sizex=0.025,
                            sizey=0.055,
                            layer="above",
                        )
                    )

        # Big, faint year label behind the plot -- classic Hans Rosling touch
        # that makes it much easier to track which frame you're on without
        # having to glance down at the small slider label.
        fig.add_annotation(
            x=0.98,
            y=0.06,
            xref="paper",
            yref="paper",
            text=str(sub["year"].min()) if not sub.empty else "",
            showarrow=False,
            font=dict(size=64, color="rgba(120,120,120,0.18)"),
            xanchor="right",
            yanchor="bottom",
        )
        # Keep that background year label in sync with every animation frame.
        for frame in fig.frames:
            frame.layout.annotations = [
                dict(
                    x=0.98,
                    y=0.06,
                    xref="paper",
                    yref="paper",
                    text=str(frame.name),
                    showarrow=False,
                    font=dict(size=64, color="rgba(120,120,120,0.18)"),
                    xanchor="right",
                    yanchor="bottom",
                )
            ]
            # update_traces(hoverinfo="none", hovertemplate=None) above only
            # patches the initial frame's traces (fig.data) -- each animation
            # frame in fig.frames carries its own separate copy of the trace
            # data with Plotly Express's default native hovertemplate still
            # attached. Without this, playing/scrubbing the timeline swaps in
            # a frame whose native hover is still active, so it renders
            # behind the custom HTML tooltip card (the duplicate/stale box).
            for trace in frame.data:
                trace.hoverinfo = "none"
                trace.hovertemplate = None

        fig.update_xaxes(
            tickprefix="$",
            tickfont=dict(size=14),
            title_font=dict(size=16),
        )
        fig.update_yaxes(
            separatethousands=True,
            tickfont=dict(size=14),
            title_font=dict(size=16),
            # On a log axis, Plotly's default ticks repeat 5/2/1 within every
            # decade (…, 5, 2, 1, 0.5, 0.2, 0.1, …), which at small font size
            # reads as a confusing wall of similar numbers with no obvious
            # order of magnitude. Restricting to one tick per decade (dtick=1
            # in log units) shows only the clean power-of-ten values --
            # 0.001, 0.01, 0.1, 1, 10 -- which is far easier to scan.
            dtick=1 if use_log else None,
        )

        fig.update_layout(
            margin=dict(l=60, r=20, t=40, b=40),
            legend_title_text="Region",
            transition=dict(duration=frame_duration, easing="cubic-in-out"),
            # Clean, readable hover box for every trace: a plain white card
            # with dark text and a thin border, instead of Plotly's default
            # of tinting the box to match the marker color (which produced
            # near-unreadable dark-red-on-red text for e.g. Asia bubbles).
            hoverlabel=dict(
                bgcolor="white",
                bordercolor="#d0d5dd",
                font=dict(color="#1f2937", size=13, family="Arial, sans-serif"),
            ),
        )
        if fig.layout.updatemenus:
            play_args = fig.layout.updatemenus[0].buttons[0].args[1]
            play_args["frame"]["duration"] = frame_duration
            play_args["frame"]["redraw"] = True
            play_args["transition"]["duration"] = int(frame_duration * 0.4)
        # Plotly Express sets redraw=False on slider steps by default (a perf
        # shortcut that only restyles trace data). That silently skips
        # applying frame.layout on each step, which is why the big year
        # watermark annotation never updated as you dragged the slider even
        # though the correct year was baked into every frame. Force redraw
        # on the slider steps too so layout-level frame changes actually
        # take effect.
        for slider in fig.layout.sliders:
            for step in slider.steps:
                step.args[1]["frame"]["redraw"] = True

            slider.currentvalue.prefix = "Year: "    

        return fig

    @app.callback(
        Output(f"{id_prefix}-custom-tooltip", "children"),
        Output(f"{id_prefix}-custom-tooltip", "style"),
        Input(f"{id_prefix}-scatter", "hoverData"),
    )
    def update_custom_tooltip(hover_data):
        hidden = {"display": "none"}
        if not hover_data or not hover_data.get("points"):
            return None, hidden

        point = hover_data["points"][0]
        cd = point.get("customdata")
        # Guard against hovering a different trace (e.g. the highlighted
        # country's trajectory line/dot), whose customdata has a different
        # shape -- that trace keeps its own native hovertemplate, so just
        # hide this custom card rather than misreading its data.
        if not isinstance(cd, (list, tuple)) or len(cd) < 5:
            return None, hidden

        population_fmt, gdp_fmt, y_fmt, iso_code, continent = cd[:5]
        country = point.get("hovertext") or ""
        accent = _CONTINENT_COLORS.get(continent, "#888888")
        flag_url = _flag_image_url(iso_code)

        # Position just above-right of the point, using the pixel bounding
        # box Plotly reports for the hovered marker (relative to the graph
        # container, which is what the tooltip Div's position:absolute is
        # relative to, since it's a sibling inside the same position:
        # relative wrapper).
        bbox = point.get("bbox") or {}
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
            "borderRadius": "10px",
            "boxShadow": "0 6px 18px rgba(15,23,42,0.18)",
            "borderLeft": f"5px solid {accent}",
            "padding": "10px 14px",
            "minWidth": "205px",
            "fontFamily": "Arial, sans-serif",
        }

        header_children = []
        if flag_url:
            header_children.append(
                html.Img(
                    src=flag_url,
                    style={
                        "width": "26px",
                        "height": "18px",
                        "objectFit": "cover",
                        "borderRadius": "3px",
                        "marginRight": "8px",
                        "boxShadow": "0 0 0 1px rgba(0,0,0,0.12)",
                    },
                )
            )
        header_children.append(
            html.Span(country, style={"fontWeight": "700", "fontSize": "15px", "color": "#111827"})
        )

        def stat_row(label, value):
            return html.Div(
                [
                    html.Span(f"{label}: ", style={"color": "#6b7280", "fontSize": "12.5px"}),
                    html.Span(value, style={"fontWeight": "600", "fontSize": "12.5px", "color": "#111827"}),
                ],
                style={"marginTop": "3px"},
            )

        children = html.Div(
            [
                html.Div(
                    header_children,
                    style={"display": "flex", "alignItems": "center", "marginBottom": "4px"},
                ),
                stat_row("GDP per capita", gdp_fmt),
                stat_row(_expand_unit_label(y_label), y_fmt),
                stat_row("Population", population_fmt),
            ]
        )
        return children, style