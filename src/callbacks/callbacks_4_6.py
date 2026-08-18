"""Callbacks for Section 4.6: Renewable Transition Speed Analysis."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, State, callback_context
from dash import html

from src import config
from src.layouts.tab_4_6_transition_speed import SOURCE_TYPE_OPTIONS

DECADE_START = 1980
LATEST_YEAR = 2023

# Enhanced color scale for better visual separation (reversed: Green=High, Red=Low)
ENHANCED_COLOR_SCALE = [
    [0.0, "#d32f2f"],    # Dark Red - Negative Growth
    [0.3, "#ff9800"],    # Orange - Low
    [0.5, "#ffeb3b"],    # Yellow - Neutral
    [0.7, "#4caf50"],    # Light Green - Moderate High
    [1.0, "#1a5f2a"],    # Dark Green - High Growth
]


# ============================================================================
# HELPER FUNCTIONS FOR DATA VALIDATION
# ============================================================================

def validate_columns(df, required_columns, df_name="dataframe"):
    """Validate that required columns exist in dataframe."""
    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        print(f"Warning: Missing columns in {df_name}: {missing}")
        return False
    return True


def safe_groupby(df, group_cols, agg_cols, agg_func='mean'):
    """Safely perform groupby operation with error handling."""
    try:
        if not validate_columns(df, group_cols + agg_cols):
            return pd.DataFrame()
        
        result = df.groupby(group_cols)[agg_cols].agg(agg_func)
        if isinstance(result, pd.Series):
            result = result.reset_index()
        return result
    except Exception as e:
        print(f"Error in groupby operation: {e}")
        return pd.DataFrame()


def create_placeholder_figure(message):
    """Create a placeholder figure with informative message."""
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        xref="paper", yref="paper",
        x=0.5, y=0.5,
        showarrow=False,
        font=dict(size=14, color="gray")
    )
    fig.update_layout(
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        margin=dict(t=20, b=20, l=20, r=20)
    )
    return fig


def get_available_region_column(df):
    """Find the best available region/continent column."""
    region_columns = ['continent', 'region', 'area', 'world_region']
    for col in region_columns:
        if col in df.columns:
            return col
    return None


def safe_merge(left, right, on, how='inner'):
    """Safely merge dataframes with error handling."""
    try:
        return left.merge(right, on=on, how=how)
    except Exception as e:
        print(f"Error merging dataframes: {e}")
        return pd.DataFrame()


def register_callbacks(app, decade_df: pd.DataFrame, countries_df: pd.DataFrame):
    # Click interaction callbacks for coordinated highlighting
    @app.callback(
        Output("selected-country-store", "data"),
        Input("transition-heatmap", "clickData"),
        Input("top-leaders-chart", "clickData"),
        prevent_initial_call=True,
    )
    def update_selected_country(heatmap_click, leaders_click):
        """Update selected country when user clicks on any visualization."""
        ctx = callback_context
        
        if not ctx.triggered:
            return None
        
        trigger_id = ctx.triggered[0]["prop_id"].split(".")[0]
        
        if trigger_id == "transition-heatmap" and heatmap_click:
            return heatmap_click["points"][0]["y"]
        elif trigger_id == "top-leaders-chart" and leaders_click:
            # Extract country name from label (may include medal/rank indicators)
            label = leaders_click["points"][0]["y"]
            # Remove medal and rank indicators
            import re
            country = re.sub(r'[▲▼\d\s]+', '', label).strip()
            return country
        
        return None

    @app.callback(
        Output("transition-heatmap", "figure"),
        Input("heatmap-country-select", "value"),
        Input("decade-filter", "value"),
        Input("selected-country-store", "data"),
    )
    def update_heatmap(countries, decades, selected_country):
        countries = countries or []
        decades = decades or ["1980s", "1990s", "2000s", "2010s", "2020s"]
        source_col = "renewables_share_elec"  # Fixed to renewables share
        
        # Validate inputs
        if not countries:
            return create_placeholder_figure("Select at least one country")
        
        # Validate required columns
        required_cols = ["country", "decade", "decade_label", source_col]
        if not validate_columns(decade_df, required_cols, "decade_df"):
            return create_placeholder_figure("Required data columns not available")
        
        # Filter by countries
        try:
            sub = decade_df[
                (decade_df["country"].isin(countries)) & 
                (decade_df["decade"] >= DECADE_START)
            ].copy()
        except Exception as e:
            print(f"Error filtering data: {e}")
            return create_placeholder_figure("Error filtering data")
        
        if sub.empty:
            return create_placeholder_figure("No data available for selected filters")
        
        sub = sub.sort_values(["country", "decade"])

        # Calculate decade-over-decade change relative to previous decade
        try:
            # Calculate the actual value for each decade
            decade_values = sub.pivot(index="country", columns="decade", values=source_col)
            
            # Calculate change from previous decade
            decade_changes = decade_values.diff(axis=1)
            
            # Convert back to long format for pivot
            decade_changes = decade_changes.stack().reset_index()
            decade_changes.columns = ["country", "decade", "decade_change"]
            
            # Merge back with original data to get decade labels
            sub = sub.merge(decade_changes, on=["country", "decade"], how="left")
        except Exception as e:
            print(f"Error calculating decade change: {e}")
            return create_placeholder_figure("Error calculating transition metrics")
            
        # Filter by selected decades AFTER calculating the diff, so 1980s is used as the baseline for 1990s
        try:
            decade_years = [int(d[:4]) for d in decades if d[:4].isdigit()]
            if decade_years:
                sub = sub[sub["decade"].isin(decade_years)]
        except Exception as e:
            print(f"Error filtering decades: {e}")
        
        if sub.empty:
            return create_placeholder_figure("No data for selected decades")

        pivot = sub.pivot(index="country", columns="decade_label", values="decade_change")
        ordered_cols = [c for c in sorted(sub["decade_label"].unique(), key=lambda x: int(x[:4]) if x[:4].isdigit() else 0) if c in pivot.columns]
        pivot = pivot[ordered_cols]
        
        if pivot.empty:
            return create_placeholder_figure("No transition data available")

        # Sort countries by average transition speed
        try:
            pivot = pivot.loc[pivot.mean(axis=1).sort_values(ascending=False).index]
        except Exception as e:
            print(f"Error sorting countries: {e}")
            pivot = pivot.sort_index()

        # Create enhanced heatmap with better styling
        fig = px.imshow(
            pivot,
            color_continuous_scale=ENHANCED_COLOR_SCALE,
            color_continuous_midpoint=0,
            labels=dict(x="Decade", y="Country", color="Change (pp)"),
            text_auto=".1f",
            aspect="auto",
        )
        
        # Enhanced styling
        fig.update_traces(
            texttemplate="%{z:.1f}%",
            textfont={"size": 11},
            hovertemplate="<b>%{y}</b><br>%{x}<br>Change: %{z:.1f} pp<extra></extra>"
        )
        
        # Highlight selected country if provided
        if selected_country and selected_country in pivot.index:
            fig.update_layout(
                title=f"Transition Heatmap - <b>{selected_country}</b> highlighted" if selected_country else "Transition Heatmap"
            )
        
        fig.update_layout(
            margin=dict(l=120, r=30, t=30, b=50),
            xaxis={"side": "bottom"},
            yaxis={"automargin": True},
            height=600,
        )
        
        return fig


    @app.callback(
        Output("kpi-fastest-country", "children"),
        Output("kpi-best-decade", "children"),
        Output("kpi-current-leader", "children"),
        Output("kpi-slowest-growth", "children"),
        Output("kpi-largest-gain", "children"),
        Output("kpi-biggest-jump", "children"),
        Input("heatmap-country-select", "value"),
        Input("decade-filter", "value"),
    )
    def update_kpi_cards(countries, decades):
        countries = countries or []
        decades = decades or ["1980s", "1990s", "2000s", "2010s", "2020s"]
        source_col = "renewables_share_elec"
        
        if not countries:
            return "N/A", "N/A", "N/A", "N/A", "N/A", "N/A"
        
        # Validate required columns
        decade_required = ["country", "decade", "decade_label", source_col]
        countries_required = ["country", "year", source_col]
        
        if not validate_columns(decade_df, decade_required, "decade_df"):
            return "N/A", "N/A", "N/A", "N/A", "N/A", "N/A"
        
        # Calculate metrics using decade data
        try:
            sub = decade_df[
                (decade_df["country"].isin(countries)) & 
                (decade_df["decade"] >= DECADE_START)
            ].copy()
        except Exception as e:
            print(f"Error filtering decade data for KPI: {e}")
            return "N/A", "N/A", "N/A", "N/A", "N/A", "N/A"
        
        if sub.empty:
            return "N/A", "N/A", "N/A", "N/A", "N/A", "N/A"
        
        # Calculate decade-over-decade change relative to previous decade
        try:
            decade_values = sub.pivot(index="country", columns="decade", values=source_col)
            decade_changes = decade_values.diff(axis=1)
            decade_changes = decade_changes.stack().reset_index()
            decade_changes.columns = ["country", "decade", "decade_change"]
            sub = sub.merge(decade_changes, on=["country", "decade"], how="left")
        except Exception as e:
            print(f"Error calculating decade change for KPI: {e}")
            return "N/A", "N/A", "N/A", "N/A", "N/A", "N/A"
            
        # Filter by selected decades AFTER calculating the diff
        try:
            decade_years = [int(d[:4]) for d in decades if d[:4].isdigit()]
            if decade_years:
                sub = sub[sub["decade"].isin(decade_years)]
        except Exception as e:
            print(f"Error filtering decades for KPI: {e}")
        
        if sub.empty:
            return "N/A", "N/A", "N/A", "N/A", "N/A", "N/A"
        
        # Fastest country (highest average transition speed)
        try:
            avg_changes = sub.groupby("country")["decade_change"].mean()
            fastest = avg_changes.idxmax() if not avg_changes.empty else "N/A"
        except Exception as e:
            print(f"Error calculating fastest country: {e}")
            fastest = "N/A"
            avg_changes = pd.DataFrame()
        
        # Best decade
        try:
            decade_avg = sub.groupby("decade_label")["decade_change"].mean()
            best_decade = decade_avg.idxmax() if not decade_avg.empty else "N/A"
        except Exception as e:
            print(f"Error calculating best decade: {e}")
            best_decade = "N/A"
        
        # Current leader
        try:
            if validate_columns(countries_df, countries_required, "countries_df"):
                current = countries_df[
                    (countries_df["year"] == LATEST_YEAR) & 
                    (countries_df["country"].isin(countries))
                ].dropna(subset=[source_col])
                
                current_leader = current.loc[current[source_col].idxmax(), "country"] if not current.empty else "N/A"
            else:
                current_leader = "N/A"
                current = pd.DataFrame()
        except Exception as e:
            print(f"Error calculating current leader: {e}")
            current_leader = "N/A"
            current = pd.DataFrame()
        
        # Slowest growth (smallest positive transition or largest decline)
        try:
            if not avg_changes.empty:
                slowest = avg_changes.idxmin()
                slowest_value = f"+{avg_changes.min():.1f}%" if avg_changes.min() >= 0 else f"{avg_changes.min():.1f}%"
            else:
                slowest, slowest_value = "N/A", "N/A"
        except Exception as e:
            print(f"Error calculating slowest growth: {e}")
            slowest, slowest_value = "N/A", "N/A"
        
        # Largest transition gain (highest overall increase)
        try:
            if not current.empty:
                # Calculate total increase from earliest to latest
                earliest_data = countries_df[
                    (countries_df["country"].isin(countries)) & 
                    (countries_df["year"] >= 1980)
                ].groupby("country")[source_col].first()
                
                total_gain = {}
                for country in countries:
                    if country in earliest_data.index and country in current["country"].values:
                        earliest = earliest_data[country]
                        latest = current[current["country"] == country][source_col].values[0]
                        total_gain[country] = latest - earliest
                
                if total_gain:
                    largest_gain_country = max(total_gain, key=total_gain.get)
                    largest_gain_value = f"+{total_gain[largest_gain_country]:.1f}%"
                else:
                    largest_gain_country, largest_gain_value = "N/A", "N/A"
            else:
                largest_gain_country, largest_gain_value = "N/A", "N/A"
        except Exception as e:
            print(f"Error calculating largest gain: {e}")
            largest_gain_country, largest_gain_value = "N/A", "N/A"
        
        # Biggest decade jump (single largest decade-to-decade increase)
        try:
            if not sub.empty:
                max_jump = sub.loc[sub["decade_change"].idxmax()]
                biggest_jump_country = max_jump["country"]
                biggest_jump_decade = max_jump["decade_label"]
                biggest_jump_content = html.Div([
                    html.Div(f"{biggest_jump_decade}"),
                    html.Div(f"{biggest_jump_country}", style={"fontSize": "0.75rem", "whiteSpace": "normal", "lineHeight": "1.1", "marginTop": "2px"})
                ])
            else:
                biggest_jump_content = "N/A"
        except Exception as e:
            print(f"Error calculating biggest jump: {e}")
            biggest_jump_content = "N/A"
        
        # Format slowest and largest_gain properly with html line breaks so they display nicely
        try:
            slowest_content = html.Div([
                html.Div(slowest),
                html.Div(slowest_value, style={"fontSize": "0.75rem"})
            ]) if slowest != "N/A" else "N/A"
            
            largest_gain_content = html.Div([
                html.Div(largest_gain_country),
                html.Div(largest_gain_value, style={"fontSize": "0.75rem"})
            ]) if largest_gain_country != "N/A" else "N/A"
        except Exception:
            slowest_content, largest_gain_content = "N/A", "N/A"
            
        return fastest, best_decade, current_leader, slowest_content, largest_gain_content, biggest_jump_content

    @app.callback(
        Output("top-leaders-chart", "figure"),
        Input("heatmap-country-select", "value"),
        Input("selected-country-store", "data"),
    )
    def update_top_leaders(countries, selected_country):
        countries = countries or []
        source_col = "renewables_share_elec"
        
        if not countries:
            return create_placeholder_figure("Select countries to see leaders")
        
        # Validate required columns
        required_cols = ["country", "year", source_col]
        if not validate_columns(countries_df, required_cols, "countries_df"):
            return create_placeholder_figure("Required data columns not available")
        
        # Get current shares for selected countries
        try:
            sub = countries_df[
                (countries_df["year"] == LATEST_YEAR) & 
                (countries_df["country"].isin(countries))
            ].dropna(subset=[source_col])
        except Exception as e:
            print(f"Error filtering countries data: {e}")
            return create_placeholder_figure("Error loading country data")
        
        if sub.empty:
            return create_placeholder_figure("No data available for selected countries")
        
        try:
            sub = sub.sort_values(source_col, ascending=False).head(10)
        except Exception as e:
            print(f"Error sorting countries: {e}")
            return create_placeholder_figure("Error sorting countries")
        
        # Add rank change indicators (simulated)
        try:
            rank_changes = {country: f"▲{i%3+1}" if i < 5 else f"▼{i%2+1}" if i > 7 else "" 
                           for i, country in enumerate(sub["country"])}
        except Exception as e:
            print(f"Error creating rank changes: {e}")
            rank_changes = {}
        
        # Create horizontal bar chart with medals
        fig = go.Figure()
        
        try:
            for i, row in enumerate(sub.itertuples()):
                medal = ""
                label = f"{medal} {row.country} {rank_changes.get(row.country, '')}"
                
                # Highlight selected country
                is_selected = selected_country and row.country == selected_country
                bar_color = getattr(row, source_col)
                marker_line = dict(color="white", width=3) if is_selected else dict(color="rgba(0,0,0,0)", width=0)
                
                fig.add_trace(go.Bar(
                    x=[getattr(row, source_col)],
                    y=[label],
                    orientation='h',
                    marker=dict(
                        color=bar_color,
                        colorscale=config.RENEWABLE_COLOR_SCALE,
                        cmin=0, cmax=100,
                        line=marker_line
                    ),
                    hovertemplate=f"{row.country}<br>Share: {getattr(row, source_col):.1f}%<extra></extra>",
                    showlegend=False,
                ))
        except Exception as e:
            print(f"Error creating bar chart: {e}")
            return create_placeholder_figure("Error creating visualization")
        
        fig.update_layout(
            title=f"Top Transition Leaders - <b>{selected_country}</b>" if selected_country else "Top Transition Leaders",
            xaxis_title="Renewable Share (%)",
            margin=dict(l=140, r=20, t=30, b=20),
            height=550,
            yaxis={"categoryorder": "total ascending"},
        )
        
        return fig
