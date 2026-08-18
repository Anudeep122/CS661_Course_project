"""Callbacks for Section 4.5: Cross-Country Renewable Energy Comparison.

Clean executive-style dashboard callbacks.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from dash import Input, Output, State, callback_context, no_update, html
import dash_bootstrap_components as dbc

from src import config
from src.layouts.tab_4_5_comparison import EVENTS, MAX_COUNTRIES


def register_callbacks(app, df: pd.DataFrame):
    """Register all callbacks for the clean comparison dashboard."""
    
    # Color palette for countries
    COLOR_PALETTE = [
        '#667eea', '#764ba2', '#f093fb', '#f5576c', '#4facfe',
        '#00f2fe', '#43e97b', '#38f9d7', '#fa709a', '#fee140'
    ]

    @app.callback(
        Output("compare-country-dropdown", "value"),
        Output("compare-country-warning", "children"),
        Input("compare-country-dropdown", "value"),
    )
    def enforce_max_countries(selected):
        selected = selected or []
        if len(selected) > MAX_COUNTRIES:
            return selected[:MAX_COUNTRIES], f"Only the first {MAX_COUNTRIES} selections are shown."
        return selected, ""

    # Main Comparison Line Chart
    @app.callback(
        Output("compare-line-chart", "figure"),
        Input("compare-country-dropdown", "value"),
        Input("compare-metric-toggle", "value"),
        Input("compare-year-slider", "value"),
    )
    def update_comparison_chart(countries, metric_mode, year_range):
        countries = (countries or [])[:MAX_COUNTRIES]
        
        if not countries:
            fig = go.Figure()
            fig.add_annotation(
                text="Select at least one country to compare",
                xref="paper", yref="paper",
                x=0.5, y=0.5,
                showarrow=False,
                font=dict(size=16, color="gray")
            )
            fig.update_layout(margin=dict(l=40, r=20, t=40, b=40))
            return fig
        
        start_year, end_year = year_range
        sub = df[
            (df["country"].isin(countries)) & 
            (df["year"] >= start_year) & 
            (df["year"] <= end_year)
        ].sort_values(["country", "year"]).copy()
        
        # Determine y-column based on metric mode
        if metric_mode == "raw":
            # Use raw renewable electricity value
            y_col = "renewables_electricity"
            y_label = "Renewable Electricity (TWh)"
        else:
            # Use renewable share
            y_col = config.RENEWABLE_METRIC
            y_label = "Renewable Share of Electricity (%)"
        
        sub = sub.dropna(subset=[y_col])
        
        fig = go.Figure()
        
        # Add traces for each country with markers
        for i, country in enumerate(countries):
            country_data = sub[sub["country"] == country]
            if country_data.empty:
                continue
            
            color = COLOR_PALETTE[i % len(COLOR_PALETTE)]
            
            # Main line with markers
            fig.add_trace(go.Scatter(
                x=country_data["year"],
                y=country_data[y_col],
                mode='lines+markers',
                name=country,
                line=dict(color=color, width=3),
                marker=dict(size=6, color=color, line=dict(width=1, color='white')),
                hovertemplate='<b>%{fullData.name}</b><br>' +
                             'Year: %{x}<br>' +
                             f'{y_label}: %{{y:.2f}}<br>' +
                             '<extra></extra>',
                connectgaps=True
            ))
            
            # Add final data point highlight
            if not country_data.empty:
                last_row = country_data.iloc[-1]
                fig.add_trace(go.Scatter(
                    x=[last_row["year"]],
                    y=[last_row[y_col]],
                    mode='markers+text',
                    name=f"{country}_final",
                    showlegend=False,
                    marker=dict(size=12, color=color, line=dict(width=2, color='white')),
                    text=[f"{last_row[y_col]:.1f}{'%' if metric_mode == 'share' else ' TWh'}"],
                    textposition="top center",
                    textfont=dict(size=11, color=color, family="Arial Black"),
                    hoverinfo='skip'
                ))
        
        # Add policy event annotations with color-coded lines
        for event_key, event_data in EVENTS.items():
            if start_year <= event_data["year"] <= end_year:
                fig.add_vline(
                    x=event_data["year"],
                    line_width=2,
                    line_dash="dash",
                    line_color="gray",
                    opacity=0.7,
                    annotation_text=event_data["label"],
                    annotation_position="top",
                    annotation_font=dict(size=10, color="gray"),
                    annotation_hovertext=event_data["description"]
                )
        
        fig.update_layout(
            xaxis_title="Year",
            yaxis_title=y_label,
            hovermode="x unified",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="center",
                x=0.5,
                font=dict(size=13),
                itemclick="toggleothers",
                itemdoubleclick="toggle"
            ),
            margin=dict(l=60, r=30, t=60, b=50),
            plot_bgcolor="rgba(255, 255, 255, 0.9)",
            paper_bgcolor="rgba(255, 255, 255, 0.95)",
            font=dict(family="Segoe UI, sans-serif"),
            xaxis=dict(
                gridcolor="rgba(0, 0, 0, 0.05)",
                zerolinecolor="rgba(0, 0, 0, 0.1)"
            ),
            yaxis=dict(
                gridcolor="rgba(0, 0, 0, 0.05)",
                zerolinecolor="rgba(0, 0, 0, 0.1)"
            )
        )
        
        return fig

    # Performance Summary Panel
    @app.callback(
        Output("performance-summary-content", "children"),
        Input("compare-country-dropdown", "value"),
        Input("compare-year-slider", "value"),
        Input("compare-metric-toggle", "value"),
    )
    def update_performance_summary(countries, year_range, metric_mode):
        countries = (countries or [])[:MAX_COUNTRIES]
        
        if not countries:
            return html.P("Select countries to view summary", className="text-muted small")
        
        start_year, end_year = year_range
        sub = df[
            (df["country"].isin(countries)) & 
            (df["year"] >= start_year) & 
            (df["year"] <= end_year)
        ].copy()
        
        if metric_mode == "raw":
            y_col = "renewables_electricity"
            unit = " TWh"
        else:
            y_col = config.RENEWABLE_METRIC
            unit = "%"
            
        sub = sub.dropna(subset=[y_col])
        if sub.empty:
            return html.P("No data available", className="text-muted small")
        
        summary = []
        
        # Current Leader - Deep Emerald
        latest_data = sub[sub["year"] == sub["year"].max()]
        if not latest_data.empty:
            leader_row = latest_data.loc[latest_data[y_col].idxmax()]
            summary.append(
                html.Div([
                    html.Strong("CURRENT LEADER", className="d-block text-muted mb-2", style={"fontSize": "0.75rem", "letterSpacing": "0.5px"}),
                    html.Div(f"{leader_row['country']}", className="fw-bold mb-1", style={"fontSize": "1.1rem", "color": "#009966"}),
                    html.Span(f"{leader_row[y_col]:.1f}{unit}", style={"color": "#009966", "fontSize": "1rem", "fontWeight": "600"})
                ], className="p-3 border rounded h-100 w-100", style={"borderLeft": "4px solid #009966", "borderColor": "#e9ecef", "display": "flex", "flexDirection": "column", "justifyContent": "center"})
            )
        
        # Fastest Growing Country
        growth_rates = []
        for country in countries:
            country_data = sub[sub["country"] == country].sort_values("year")
            if len(country_data) >= 2:
                first_val = country_data.iloc[0][y_col]
                last_val = country_data.iloc[-1][y_col]
                years = len(country_data) - 1
                if first_val > 0:
                    cagr = ((last_val / first_val) ** (1/years) - 1) * 100
                    growth_rates.append((country, cagr))
        
        if growth_rates:
            fastest = max(growth_rates, key=lambda x: x[1])
            summary.append(
                html.Div([
                    html.Strong("FASTEST GROWTH", className="d-block text-muted mb-2", style={"fontSize": "0.75rem", "letterSpacing": "0.5px"}),
                    html.Div(f"{fastest[0]}", className="fw-bold mb-1", style={"fontSize": "1.1rem", "color": "#16A34A"}),
                    html.Span(f"{fastest[1]:.1f}% CAGR", style={"color": "#16A34A", "fontSize": "1rem", "fontWeight": "600"})
                ], className="p-3 border rounded h-100 w-100", style={"borderLeft": "4px solid #16A34A", "borderColor": "#e9ecef", "display": "flex", "flexDirection": "column", "justifyContent": "center"})
            )
        
        # Highest Long-Term Improvement
        improvements = []
        for country in countries:
            country_data = sub[sub["country"] == country].sort_values("year")
            if len(country_data) >= 2:
                first_val = country_data.iloc[0][y_col]
                last_val = country_data.iloc[-1][y_col]
                improvements.append((country, last_val - first_val))
        
        if improvements:
            largest = max(improvements, key=lambda x: x[1])
            summary.append(
                html.Div([
                    html.Strong("HIGHEST IMPROVEMENT", className="d-block text-muted mb-2", style={"fontSize": "0.75rem", "letterSpacing": "0.5px"}),
                    html.Div(f"{largest[0]}", className="fw-bold mb-1", style={"fontSize": "1.1rem", "color": "#0F766E"}),
                    html.Span(f"+{largest[1]:.1f}{unit}", style={"color": "#0F766E", "fontSize": "1rem", "fontWeight": "600"})
                ], className="p-3 border rounded h-100 w-100", style={"borderLeft": "4px solid #0F766E", "borderColor": "#e9ecef", "display": "flex", "flexDirection": "column", "justifyContent": "center"})
            )
        
        # Slowest Growing Country
        if growth_rates:
            slowest = min(growth_rates, key=lambda x: x[1])
            summary.append(
                html.Div([
                    html.Strong("SLOWEST GROWTH", className="d-block text-muted mb-2", style={"fontSize": "0.75rem", "letterSpacing": "0.5px"}),
                    html.Div(f"{slowest[0]}", className="fw-bold mb-1", style={"fontSize": "1.1rem", "color": "#B45309"}),
                    html.Span(f"{slowest[1]:.1f}% CAGR", style={"color": "#B45309", "fontSize": "1rem", "fontWeight": "600"})
                ], className="p-3 border rounded h-100 w-100", style={"borderLeft": "4px solid #B45309", "borderColor": "#e9ecef", "display": "flex", "flexDirection": "column", "justifyContent": "center"})
            )
        
        # Lowest Renewable Share - Deep Red
        if not latest_data.empty:
            lowest_row = latest_data.loc[latest_data[y_col].idxmin()]
            summary.append(
                html.Div([
                    html.Strong("LOWEST SHARE", className="d-block text-muted mb-2", style={"fontSize": "0.75rem", "letterSpacing": "0.5px"}),
                    html.Div(f"{lowest_row['country']}", className="fw-bold mb-1", style={"fontSize": "1.1rem", "color": "#B91C1C"}),
                    html.Span(f"{lowest_row[y_col]:.1f}{unit}", style={"color": "#B91C1C", "fontSize": "1rem", "fontWeight": "600"})
                ], className="p-3 border rounded h-100 w-100", style={"borderLeft": "4px solid #B91C1C", "borderColor": "#e9ecef", "display": "flex", "flexDirection": "column", "justifyContent": "center"})
            )
        
        return html.Div(summary, style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gridTemplateRows": "1fr 1fr", "gap": "10px", "height": "100%"})
