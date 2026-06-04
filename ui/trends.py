import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from config import COLORS, CHART_COLORS
from utils.theme import apply_theme
from analytics.trends import week_over_week, month_over_month
from analytics.insights import trends_text


def _is_dark():
    return st.session_state.get("dark_mode", False)


def render_trends(data):
    dark = _is_dark()
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:0.75rem;margin-bottom:0.15rem;">
        <h1 style="font-size:1.5rem;font-weight:700;color:{COLORS['text_dark']};margin:0;">Trends</h1>
        <span style="background:{COLORS['primary_light']};color:{COLORS['primary_dark']};font-size:0.7rem;font-weight:600;padding:0.15rem 0.5rem;border-radius:999px;">EXPLORE</span>
    </div>
    <p style="color:{COLORS['text_muted']};font-size:0.85rem;margin:0 0 1.25rem 0;">Explore patterns across time</p>
    """, unsafe_allow_html=True)

    metric_options = {
        "Heart Rate": ("heart_rate", "value"),
        "HRV": ("hrv", "value"),
        "Stress": ("stress", "value"),
        "Body Battery": ("body_battery", "value"),
        "Sleep Duration": ("sleep", "duration_seconds"),
        "Sleep Score": ("sleep", "sleep_score"),
        "Steps": ("daily_stats", "steps"),
        "Calories": ("daily_stats", "calories"),
        "Resting HR": ("daily_stats", "resting_hr"),
    }

    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        selected = st.selectbox("Metric", list(metric_options.keys()), index=1, key="trend_metric")
    with col2:
        window = st.selectbox("Smoothing", ["None", "7 days", "14 days", "30 days"], index=1, key="trend_window")
    with col3:
        period = st.selectbox("Period", ["30 days", "60 days", "90 days"], index=0, key="trend_period")

    key, val_col = metric_options[selected]
    df = data.get(key, pd.DataFrame())

    if df.empty or val_col not in df.columns:
        st.info(f"No {selected} data available yet.")
        return

    df_plot = df.copy()
    if "timestamp" in df_plot.columns:
        df_plot["date"] = pd.to_datetime(df_plot["timestamp"])
        agg = df_plot.set_index("date").resample("1D")[val_col].mean().dropna().reset_index()
    elif "date" in df_plot.columns:
        agg = df_plot[["date", val_col]].dropna().copy()
        agg["date"] = pd.to_datetime(agg["date"])
        agg = agg.sort_values("date")
    else:
        st.info("No time data available.")
        return

    period_days = {"30 days": 30, "60 days": 60, "90 days": 90}[period]
    agg = agg.tail(period_days)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=agg["date"], y=agg[val_col],
        mode="lines+markers",
        line=dict(color=CHART_COLORS["primary"], width=2, shape="spline"),
        marker=dict(size=5, color=CHART_COLORS["primary"]),
        fill="tozeroy", fillcolor=CHART_COLORS["fill_primary"],
        name=selected, hovertemplate="%{y:.1f}<extra></extra>",
    ))

    window_map = {"7 days": 7, "14 days": 14, "30 days": 30}
    if window != "None":
        w = window_map[window]
        agg["rolling"] = agg[val_col].rolling(w, min_periods=1).mean()
        fig.add_trace(go.Scatter(
            x=agg["date"], y=agg["rolling"],
            mode="lines", line=dict(color=CHART_COLORS["coral"], width=2, dash="dot"),
            name=f"{w}d avg", hovertemplate="%{y:.1f}<extra></extra>",
        ))

    apply_theme(fig, dark)
    fig.update_layout(height=450)
    st.plotly_chart(fig, use_container_width=True, key="trend_chart")

    col1, col2 = st.columns(2)
    with col1:
        wow_pct, _ = week_over_week(agg, val_col)
        mom_pct, _ = month_over_month(agg, val_col)
        st.markdown(f"""
        <div class="card">
            <p style="color:{COLORS['text_muted']};font-size:0.75rem;text-transform:uppercase;letter-spacing:0.05em;margin:0 0 0.5rem;">Change</p>
            <p style="color:{COLORS['text_primary']};font-size:0.95rem;margin:0;">{trends_text(selected, wow_pct, mom_pct)}</p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        recent_val = agg[val_col].iloc[-1] if not agg.empty else None
        avg_val = agg[val_col].tail(30).mean() if len(agg) >= 30 else agg[val_col].mean()
        dir_text = "above" if recent_val and avg_val and recent_val > avg_val else "below"
        st.markdown(f"""
        <div class="card">
            <p style="color:{COLORS['text_muted']};font-size:0.75rem;text-transform:uppercase;letter-spacing:0.05em;margin:0 0 0.5rem;">Latest vs 30d Avg</p>
            <p style="color:{COLORS['text_primary']};font-size:1.1rem;font-weight:600;margin:0;" aria-label="Latest {recent_val:.1f} is {dir_text} 30-day average of {avg_val:.1f}">
                {recent_val:.1f} vs {avg_val:.1f}</p>
        </div>
        """, unsafe_allow_html=True)

    with st.expander("Raw Data", expanded=False):
        st.dataframe(agg.tail(30), use_container_width=True, hide_index=True)
