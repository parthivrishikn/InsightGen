import warnings
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

COLOR_PRIMARY = "#8B5CF6"    # Vibrant Violet
COLOR_SECONDARY = "#06B6D4"  # Electric Cyan
COLOR_BG_DARK = "#1E1E2E"

PLOT_LAYOUT_THEME = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter, system-ui, sans-serif", size=12, color="#E2E8F0"),
    margin=dict(l=40, r=20, t=40, b=40),
    hoverlabel=dict(
        bgcolor="#1E293B",
        font_size=13,
        font_family="Inter, system-ui, sans-serif",
    ),
    xaxis=dict(
        gridcolor="#334155",
        linecolor="#475569",
        zerolinecolor="#334155",
        tickfont=dict(color="#94A3B8"),
    ),
    yaxis=dict(
        gridcolor="#334155",
        linecolor="#475569",
        zerolinecolor="#334155",
        tickfont=dict(color="#94A3B8"),
    ),
)


def build_charts(df: pd.DataFrame) -> list:
    """
    Generate up to 4 interactive Plotly figures for the Overview tab:
    1. Numeric distribution histogram with marginal box plot
    2. Top category horizontal bar chart
    3. Correlation heatmap
    4. Time-series line chart (if a date column exists)
    """
    figures = []

    numeric_cols = [
        c
        for c in df.select_dtypes(include="number").columns
        if not any(x in str(c).lower() for x in ["id", "zip", "code", "postal"])
    ]

    object_cols = [
        c
        for c in df.select_dtypes(include=["object", "category", "string"]).columns
        if 1 < df[c].nunique() < 50
    ]

    date_col = None
    for col in df.columns:
        col_lower = str(col).lower()
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            date_col = col
            break
        if "date" in col_lower or "time" in col_lower:
            sample = df[col].dropna().head(5)
            if not sample.empty:
                try:
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", UserWarning)
                        pd.to_datetime(sample, errors="raise")
                    date_col = col
                    break
                except (ValueError, TypeError):
                    pass

    # --- CHART 1: Numeric Distribution ---
    if numeric_cols:
        primary_num = next(
            (c for cand in ["sales", "profit", "revenue", "amount", "income", "price"] for c in numeric_cols if cand in str(c).lower()),
            numeric_cols[0],
        )
        fig1 = px.histogram(
            df,
            x=primary_num,
            nbins=30,
            title=f"Distribution of {primary_num}",
            color_discrete_sequence=[COLOR_PRIMARY],
            marginal="box",
        )
        fig1.update_layout(**PLOT_LAYOUT_THEME)
        fig1.update_traces(marker_line_color="#1E1E2E", marker_line_width=0.5, opacity=0.85)
        figures.append(fig1)
    else:
        figures.append(None)

    # --- CHART 2: Top Categories Bar Chart ---
    if object_cols:
        primary_cat = next(
            (c for cand in ["category", "sub-category", "region", "segment", "department"] for c in object_cols if cand in str(c).lower()),
            object_cols[0],
        )
        top_cats = df[primary_cat].value_counts().head(10).reset_index()
        top_cats.columns = [primary_cat, "Count"]
        top_cats = top_cats.sort_values(by="Count", ascending=True)

        fig2 = px.bar(
            top_cats,
            x="Count",
            y=primary_cat,
            orientation="h",
            title=f"Top {primary_cat} Breakdown",
            color="Count",
            color_continuous_scale=[COLOR_SECONDARY, COLOR_PRIMARY],
        )
        fig2.update_layout(**PLOT_LAYOUT_THEME)
        fig2.update_layout(coloraxis_showscale=False)
        fig2.update_traces(marker_line_color="#1E1E2E", marker_line_width=0.5, opacity=0.9)
        figures.append(fig2)
    else:
        figures.append(None)

    # --- CHART 3: Correlation Heatmap ---
    valid_corr_cols = [c for c in numeric_cols if df[c].dropna().nunique() > 1]
    if len(valid_corr_cols) >= 2:
        corr_df = df[valid_corr_cols].corr()
        fig3 = go.Figure(
            data=go.Heatmap(
                z=corr_df.values,
                x=list(corr_df.columns),
                y=list(corr_df.columns),
                colorscale=[[0.0, COLOR_BG_DARK], [0.5, COLOR_PRIMARY], [1.0, COLOR_SECONDARY]],
                zmin=-1,
                zmax=1,
                text=np.round(corr_df.values, 2),
                texttemplate="%{text}",
                hovertemplate="Correlation: %{z:.2f}<extra></extra>",
            )
        )
        fig3.update_layout(**PLOT_LAYOUT_THEME)
        fig3.update_layout(
            title="Correlation Matrix",
            yaxis_autorange="reversed",
            margin=dict(l=60, r=20, t=40, b=60),
        )
        figures.append(fig3)
    else:
        figures.append(None)

    # --- CHART 4: Time-Series Trend ---
    if date_col and numeric_cols:
        ts_num = next(
            (c for cand in ["sales", "profit", "revenue", "amount"] for c in numeric_cols if cand in str(c).lower()),
            numeric_cols[0],
        )
        try:
            ts_df = df[[date_col, ts_num]].copy()
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                ts_df[date_col] = pd.to_datetime(ts_df[date_col], errors="coerce")
            ts_df = ts_df.dropna(subset=[date_col, ts_num])

            if not ts_df.empty:
                span_days = (ts_df[date_col].max() - ts_df[date_col].min()).days
                if span_days > 180:
                    ts_grouped = ts_df.groupby(pd.Grouper(key=date_col, freq="ME")).sum(numeric_only=True).reset_index()
                    title_suffix = "Monthly Trend"
                elif span_days > 14:
                    ts_grouped = ts_df.groupby(pd.Grouper(key=date_col, freq="W")).sum(numeric_only=True).reset_index()
                    title_suffix = "Weekly Trend"
                else:
                    ts_grouped = ts_df.groupby(date_col).sum(numeric_only=True).reset_index()
                    title_suffix = "Daily Trend"

                fig4 = px.line(
                    ts_grouped,
                    x=date_col,
                    y=ts_num,
                    title=f"{ts_num} {title_suffix}",
                    color_discrete_sequence=[COLOR_SECONDARY],
                )
                fig4.update_traces(
                    line=dict(width=3, color=COLOR_SECONDARY),
                    mode="lines+markers",
                    marker=dict(size=6, color=COLOR_PRIMARY, symbol="circle"),
                )
                fig4.update_layout(**PLOT_LAYOUT_THEME)
                figures.append(fig4)
            else:
                figures.append(None)
        except Exception as e:
            print(f"Error building time series: {e}")
            figures.append(None)
    else:
        figures.append(None)

    while len(figures) < 4:
        figures.append(None)

    return figures[:4]
