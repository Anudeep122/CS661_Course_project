"""Callbacks for Section 4.7: Country Transition Explorer."""

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import dash
from dash import Input, Output, html, dcc
import dash_bootstrap_components as dbc
from src.layouts.tab_4_7_event_analysis import EVENTS

# Sources to analyze for the diverging bar
SOURCES = ["coal", "oil", "gas", "nuclear", "hydro", "wind", "solar", "biofuel"]

def register_callbacks(app, df: pd.DataFrame):
    @app.callback(
        [
            Output("event-bar-chart", "figure"),
            Output("event-carbon-line", "figure"),
            Output("event-insights-container", "children"),
            Output("event-bar-chart-col", "width"),
            Output("event-carbon-line-col", "style"),
            Output("event-insights-col", "width"),
        ],
        [
            Input("event-country-select", "value"),
            Input("event-select", "value"),
            Input("event-window-select", "value"),
            Input("event-metric-toggle", "value"),
        ]
    )
    def update_event_analysis(country, event_key, window, metric_mode):
        if not country or not event_key:
            return go.Figure(), go.Figure(), html.Div("Select a country and event."), 5, {"display": "block"}, 3
            
        event = EVENTS[event_key]
        event_year = event["year"]
        
        before_start, before_end = event_year - window, event_year - 1
        after_start, after_end = event_year + 1, event_year + window
        
        sub = df[(df["country"] == country) & (df["year"] >= before_start) & (df["year"] <= after_end)].sort_values("year")
        
        if sub.empty:
            return go.Figure(), go.Figure(), dbc.Alert(f"No data found for {country} around {event_year}.", color="warning"), 5, {"display": "block", "height": "100%"}, 3
            
        before_df = sub[sub["year"].between(before_start, before_end)]
        after_df = sub[sub["year"].between(after_start, after_end)]
        
        # Calculate Deltas
        source_data = {}
        total_fossil_decrease = 0
        total_renewable_increase = 0
        net_change = 0
        
        for source in SOURCES:
            if metric_mode == "percent":
                col = f"{source}_share_elec"
            else:
                col = f"{source}_electricity"
                
            if col in before_df.columns and col in after_df.columns:
                b_val = before_df[col].mean()
                a_val = after_df[col].mean()
                if not pd.isna(b_val) and not pd.isna(a_val):
                    delta = a_val - b_val
                    source_data[source] = {"b_val": b_val, "a_val": a_val, "delta": delta}
                    net_change += delta
                    
                    if source in ["coal", "oil", "gas"] and delta < 0:
                        total_fossil_decrease += delta
                    elif source in ["wind", "solar", "hydro", "biofuel"] and delta > 0:
                        total_renewable_increase += delta
        
        if not source_data:
            return go.Figure(), go.Figure(), dbc.Alert(f"Insufficient data for {country} in this period.", color="warning"), 5, {"display": "block", "height": "100%"}, 3
            
        unit = "pp" if metric_mode == "percent" else "TWh"
            
        # Create Diverging Bar Chart
        ordered_sources = [s for s in ["coal", "oil", "gas", "nuclear", "biofuel", "hydro", "wind", "solar"] if s in source_data]
        y_labels = [s.capitalize() for s in ordered_sources]
        x_values = [source_data[s]["delta"] for s in ordered_sources]
        
        hovertext = []
        colors = []
        
        for s in ordered_sources:
            data = source_data[s]
            val_change = data["delta"]
            color = "#e74c3c" if val_change < 0 else "#2ecc71"
            colors.append(color)
            
            if metric_mode == "percent":
                change_type = "increase" if val_change > 0 else "drop"
                txt = f"<b>{s.capitalize()}</b><br>Initial: {data['b_val']:.2f}%<br>Final: {data['a_val']:.2f}%<br><b>Change: {abs(val_change):.2f} pp {change_type}</b>"
            else:
                pct_change = (abs(val_change) / data["b_val"] * 100) if data["b_val"] > 0 else 0
                arrow = "↑" if val_change > 0 else "↓"
                txt = f"<b>{s.capitalize()}</b><br>{data['b_val']:.2f} → {data['a_val']:.2f} (TWh)<br><b>Change: {abs(val_change):.2f} TWh ({pct_change:.2f}% {arrow})</b>"
            hovertext.append(txt)
            
        if metric_mode != "percent":
            y_labels.append("<b>Net Change</b>")
            x_values.append(net_change)
            colors.append("#3498db")
            hovertext.append(f"<b>Net Grid Change</b><br><br><b>Change: {abs(net_change):.2f} TWh</b>")
        
        fig_bar = go.Figure(go.Bar(
            x=x_values,
            y=y_labels,
            orientation='h',
            marker_color=colors,
            hovertext=hovertext,
            hovertemplate="%{hovertext}<extra></extra>",
            hoverlabel=dict(
                bgcolor=colors,
                font_size=13,
                font_family="Segoe UI, Arial, sans-serif",
                font_color="white",
                bordercolor="white"
            )
        ))
        
        min_x = min(x_values) if x_values else 0
        max_x = max(x_values) if x_values else 0
        limit_val = max(abs(min_x), abs(max_x)) * 1.15
        if limit_val == 0: limit_val = 1
        
        title_suffix = "(% Contribution)" if metric_mode == "percent" else "(TWh)"
        
        fig_bar.update_layout(
            title=dict(text=f"Change in Avg Annual Generation {title_suffix}", x=0.5, xanchor="center", font=dict(size=14)),
            xaxis_title=f"Delta ({unit})",
            yaxis_title="",
            plot_bgcolor="white",
            paper_bgcolor="white",
            margin=dict(l=80, r=40, t=30, b=20),
            xaxis=dict(zeroline=True, zerolinewidth=2, zerolinecolor="black", gridcolor="#f0f0f0", range=[-limit_val, limit_val]),
            autosize=True
        )
        
        # Check Carbon Data
        has_carbon = False
        fig_line = go.Figure()
        carbon_col = "carbon_intensity_elec"
        c_before = None
        c_after = None
        c_delta = None
        
        if event_key in ["kyoto_1997", "chernobyl_1986"]:
            pass
        elif carbon_col in sub.columns and sub[carbon_col].notna().any():
            has_carbon = True
            fig_line = px.line(
                sub, x="year", y=carbon_col, 
                markers=True
            )
            fig_line.add_vline(x=event_year, line_dash="dash", line_color="gray")
            
            # Format hover tooltip
            fig_line.update_traces(hovertemplate="<b>Year: %{x}</b><br>gCO2/kWh: %{y:.2f}<extra></extra>")
            
            max_c = sub[carbon_col].max()
            upper_limit = max_c * 1.5 if not pd.isna(max_c) else None
            
            # Add Shading and Legend boxes for Before/After
            fig_line.add_vrect(x0=before_start, x1=event_year, fillcolor="#e74c3c", opacity=0.04, layer="below", line_width=0)
            fig_line.add_vrect(x0=event_year, x1=after_end, fillcolor="#2ecc71", opacity=0.04, layer="below", line_width=0)
            
            fig_line.add_annotation(x=0.03, y=0.98, xref="paper", yref="paper", text="<b>Before</b>", showarrow=False, bgcolor="white", bordercolor="lightgray", borderpad=4, font=dict(color="#333", size=13))
            fig_line.add_annotation(x=0.97, y=0.98, xref="paper", yref="paper", text="<b>After</b>", showarrow=False, bgcolor="white", bordercolor="lightgray", borderpad=4, font=dict(color="#333", size=13))
            
            # Add Event name at the top of the midline
            fig_line.add_annotation(x=event_year, y=upper_limit*0.95, text=f"<b>{event['label']}</b>", showarrow=False, font=dict(color="#555", size=12), bgcolor="rgba(255,255,255,0.7)")
            
            fig_line.update_layout(
                title=dict(text="Carbon emission on energy production", x=0.5, xanchor='center', font=dict(size=14)),
                plot_bgcolor="white", paper_bgcolor="white",
                margin=dict(l=50, r=20, t=30, b=20),
                xaxis_title="Year",
                yaxis_title="gCO2/kWh",
                yaxis=dict(rangemode="tozero", range=[0, upper_limit]),
                xaxis=dict(gridcolor="#f0f0f0"),
                autosize=True
            )
            
            cb_df = before_df[carbon_col].dropna()
            ca_df = after_df[carbon_col].dropna()
            if not cb_df.empty and not ca_df.empty:
                c_before = cb_df.mean()
                c_after = ca_df.mean()
                c_delta = c_after - c_before

        # Find largest inc/dec for insights
        max_inc_source = ("None", {"delta": 0})
        max_dec_source = ("None", {"delta": 0})
        
        if source_data:
            max_inc_source = max(source_data.items(), key=lambda x: x[1]["delta"])
            max_dec_source = min(source_data.items(), key=lambda x: x[1]["delta"])
            
        # Build Insights panel
        insight_cards = []
        
        def make_card(title, value, color_class):
            return dbc.Card(
                dbc.CardBody([
                    html.H6(title, className="text-muted small mb-0"),
                    html.H5(value, className=f"fw-bold {color_class} mb-0")
                ], className="p-2"),
                className="shadow-sm mb-1 border-0"
            )
            
        driver_source = "None"
        if source_data:
            driver_source = max(source_data.items(), key=lambda x: abs(x[1]["delta"]))[0].capitalize()
            insight_cards.append(make_card("Transition Driver", driver_source, "text-primary"))
            
        if max_dec_source[1]["delta"] < 0:
            insight_cards.append(make_card("Largest Decrease", f"{max_dec_source[0].capitalize()} ({max_dec_source[1]['delta']:.1f} {unit})", "text-danger"))
        if max_inc_source[1]["delta"] > 0:
            insight_cards.append(make_card("Largest Increase", f"{max_inc_source[0].capitalize()} (+{max_inc_source[1]['delta']:.1f} {unit})", "text-success"))
            
        insight_cards.append(make_card("Total Fossil Decrease", f"{total_fossil_decrease:.1f} {unit}", "text-danger" if total_fossil_decrease < 0 else "text-muted"))
        insight_cards.append(make_card("Total Renewable Increase", f"+{total_renewable_increase:.1f} {unit}", "text-success" if total_renewable_increase > 0 else "text-muted"))
        
        if c_delta is not None:
            c_color = "text-success" if c_delta < 0 else "text-danger"
            insight_cards.append(make_card("Carbon Intensity Change", f"{c_delta:+.1f} gCO2/kWh", c_color))
            
        # Narrative
        narrative_parts = []
        if max_dec_source[1]["delta"] < 0:
            narrative_parts.append(f"reduced its {max_dec_source[0]} generation substantially")
        if max_inc_source[1]["delta"] > 0:
            narrative_parts.append(f"expanded {max_inc_source[0]} generation")
            
        narrative = f"During the ±{window}-year window centered on the {event['label']}, {country} "
        if len(narrative_parts) == 2:
            narrative += narrative_parts[0] + " while it " + narrative_parts[1] + ". "
        elif len(narrative_parts) == 1:
            narrative += narrative_parts[0] + ". "
        else:
            narrative += "maintained a relatively stable energy mix. "
            
        if c_delta is not None:
            if c_delta < -10:
                narrative += f"This coincided with a significant reduction in carbon intensity ({c_delta:.1f} gCO2/kWh)."
            elif c_delta > 10:
                narrative += f"This coincided with an increase in carbon intensity ({c_delta:+.1f} gCO2/kWh)."
            else:
                narrative += f"Carbon intensity remained relatively stable ({c_delta:+.1f} gCO2/kWh)."
                
        insights_children = [
            html.H6("Transition Insights", className="fw-bold mb-1"),
            html.Div(insight_cards, style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "6px", "marginBottom": "8px"}),
            html.P(narrative, className="small text-muted p-2 mb-0 bg-light rounded")
        ]
        
        # Add Professional Disclaimer Box for Pre-2000 events
        if event_key in ["kyoto_1997", "chernobyl_1986"]:
            disclaimer = dbc.Card(
                dbc.CardBody([
                    html.Strong("Note: ", style={"color": "#666"}),
                    html.Span(f"Carbon intensity data is consistently available globally only post-2000. {event['label']} occurred in {event_year}.")
                ], className="p-2"),
                className="border-0 shadow-sm mt-1 bg-light text-muted small",
                style={"borderLeft": "4px solid #aaa"}
            )
            insights_children.append(disclaimer)

        insights_col_children = insights_children

        if has_carbon:
            return fig_bar, fig_line, insights_col_children, 5, {"display": "block", "height": "100%"}, 3
        else:
            return fig_bar, go.Figure(), insights_col_children, 8, {"display": "none"}, 4



